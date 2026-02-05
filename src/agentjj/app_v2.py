"""Goal-based autonomous agent application - v2."""

import asyncio
from datetime import datetime
from typing import Optional

from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical, Center
from textual.widgets import Static, Footer, Header
from textual import work

from .config import Config
from .models.goal import (
    ProjectGoal, ExecutionPlan, Phase, ExecutionStep,
    GoalStatus, PhaseStatus, StepStatus
)
from .services.claude_service import ClaudeService
from .services.planning_service import PlanningService
from .services.providers import ProviderType
from .services.execution_manager import ExecutionManager, ExecutionEvent, ExecutionCallback
from .services.file_service import FileService
from .widgets.goal_input_modal import GoalInputModal
from .widgets.plan_review_modal import PlanReviewModal
from .widgets.provider_select_modal import ProviderSelectModal
from .widgets.theme_select_modal import ThemeSelectModal
from .themes import THEMES, get_theme_css
from .widgets.execution_panel import ExecutionPanel
from .widgets.gemini_panel import GeminiPanel
from .widgets.claude_panel import ClaudePanel
from .widgets.status_bar import StatusBar
from .banner import get_splash_content


class SplashScreen(Static):
    """Splash screen with ASCII art banner."""

    DEFAULT_CSS = """
    SplashScreen {
        width: 100%;
        height: 100%;
        content-align: center middle;
        text-align: center;
    }
    """

    def __init__(self):
        super().__init__(get_splash_content())


class AgentJJV2App(App):
    """Goal-based autonomous agent TUI application."""

    CSS = """
    Screen {
        layout: grid;
        grid-size: 1;
        grid-rows: 1fr auto;
    }

    #splash-container {
        width: 100%;
        height: 100%;
        align: center middle;
    }

    #main-container {
        height: 100%;
    }

    #left-panel {
        width: 1fr;
        height: 100%;
    }

    #right-panel {
        width: 1fr;
        height: 100%;
    }

    #goal-status {
        height: auto;
        padding: 1;
        background: $primary-darken-2;
        border: solid $primary;
        margin-bottom: 1;
    }

    ClaudePanel {
        height: 1fr;
    }

    ExecutionPanel {
        height: 1fr;
    }

    GeminiPanel {
        height: 1fr;
    }
    """

    BINDINGS = [
        Binding("ctrl+q", "quit", "종료", show=True),
        Binding("ctrl+g", "new_goal", "새 목표", show=True),
        Binding("ctrl+p", "pause_resume", "일시정지/재개", show=True),
        Binding("ctrl+c", "cancel", "취소", show=True),
        Binding("ctrl+shift+p", "switch_provider", "Provider 변경", show=True),
        Binding("ctrl+t", "change_theme", "테마 변경", show=True),
        Binding("y", "approve_step", "단계 승인", show=False),
        Binding("n", "skip_step", "단계 건너뛰기", show=False),
        Binding("f1", "show_help", "도움말", show=True),
    ]

    TITLE = "AgentJJ v2 - Goal-Based Autonomous Agent"

    def __init__(self, config: Config):
        """Initialize the application."""
        super().__init__()
        self.config = config

        # Services
        self.claude_service = ClaudeService(config.claude_command, config.working_directory)
        self.file_service = FileService(config.working_directory)

        # Initialize planning service with provider from config
        provider_type = ProviderType(config.planning_provider.value)
        self.planning_service = PlanningService(
            api_key=config.get_api_key_for_provider(config.planning_provider),
            model_id=config.planning_model or config.get_default_model_for_provider(config.planning_provider),
            provider_type=provider_type,
            base_url=config.ollama_base_url if config.planning_provider.value == "ollama" else None,
        )

        # Execution manager with callbacks
        self.execution_manager = ExecutionManager(
            claude_service=self.claude_service,
            callbacks=ExecutionCallback(
                on_event=self._on_execution_event,
                on_output=self._on_execution_output,
                on_approval_needed=self._on_approval_needed,
            )
        )

        # Current goal
        self.current_goal: Optional[ProjectGoal] = None

        # Approval state
        self._pending_approval: Optional[asyncio.Future] = None
        self._approval_step: Optional[ExecutionStep] = None

        # Splash screen state
        self._show_splash = True

        # Theme state
        self._current_theme = "dracula"  # Default theme

    def compose(self) -> ComposeResult:
        """Compose the application layout."""
        if self._show_splash:
            with Center(id="splash-container"):
                yield SplashScreen()
            yield StatusBar()
        else:
            with Horizontal(id="main-container"):
                # Left panel: Claude output
                with Vertical(id="left-panel"):
                    yield Static("📋 Claude 실행 결과", id="claude-header")
                    yield ClaudePanel()

                # Right panel: Goal status + Gemini interaction
                with Vertical(id="right-panel"):
                    yield Static(self._get_goal_status_text(), id="goal-status")
                    yield ExecutionPanel(id="execution-panel")

            yield StatusBar()

    def _get_goal_status_text(self) -> str:
        """Get goal status display text."""
        provider_info = f"[dim]AI: {self.planning_service.provider_name}[/dim]"

        if not self.current_goal:
            return f"[bold]🎯 목표 없음[/bold] - Ctrl+G로 새 목표 설정\n{provider_info}"

        goal = self.current_goal
        status_emoji = {
            GoalStatus.DRAFT: "📝",
            GoalStatus.PLANNING: "🔄",
            GoalStatus.PLANNED: "📋",
            GoalStatus.EXECUTING: "🚀",
            GoalStatus.PAUSED: "⏸️",
            GoalStatus.COMPLETED: "✅",
            GoalStatus.FAILED: "❌",
        }
        emoji = status_emoji.get(goal.status, "❓")

        if goal.plan:
            progress = int(goal.plan.progress * 100)
            return (
                f"[bold]{emoji} {goal.title}[/bold]\n"
                f"진행률: {progress}% | 상태: {goal.status.value} | {provider_info}"
            )
        return f"[bold]{emoji} {goal.title}[/bold]\n상태: {goal.status.value} | {provider_info}"

    def _update_goal_status(self) -> None:
        """Update goal status display."""
        try:
            status_widget = self.query_one("#goal-status", Static)
            status_widget.update(self._get_goal_status_text())
        except Exception:
            pass

    def on_mount(self) -> None:
        """Set up initial state after mounting."""
        if self._show_splash:
            self.set_timer(2.0, self._hide_splash)
            self.status_bar.set_status("Loading... Press any key to skip")
        else:
            self._setup_main_ui()

    def _hide_splash(self) -> None:
        """Hide splash and show main UI."""
        if self._show_splash:
            self._show_splash = False
            self.refresh(recompose=True)

    def _setup_main_ui(self) -> None:
        """Set up the main UI after splash."""
        self.status_bar.set_status("Ctrl+G: 새 목표 | Ctrl+P: 일시정지 | F1: 도움말")

    def on_key(self, event) -> None:
        """Handle key events."""
        if self._show_splash:
            self._hide_splash()

    @property
    def status_bar(self) -> StatusBar:
        """Get the status bar."""
        return self.query_one(StatusBar)

    @property
    def claude_panel(self) -> ClaudePanel:
        """Get the Claude panel."""
        return self.query_one(ClaudePanel)

    @property
    def execution_panel(self) -> ExecutionPanel:
        """Get the execution panel."""
        return self.query_one("#execution-panel", ExecutionPanel)

    # ==================== Goal Management ====================

    @work
    async def action_new_goal(self) -> None:
        """Create a new goal."""
        if self._show_splash:
            return

        # If executing, confirm cancellation
        if self.execution_manager.is_running:
            self.notify("실행 중인 목표가 있습니다. 먼저 중단해주세요.", severity="warning")
            return

        # Open goal input modal
        goal = await self.push_screen_wait(GoalInputModal())

        if goal:
            self.current_goal = goal
            self._update_goal_status()
            await self._plan_goal(goal)

    async def _plan_goal(self, goal: ProjectGoal) -> None:
        """Create execution plan for a goal."""
        goal.status = GoalStatus.PLANNING
        goal.add_log("planning_started", "계획 수립 시작")
        self._update_goal_status()

        self.status_bar.set_status("Gemini가 실행 계획을 수립 중...", show_spinner=True)
        self.execution_panel.write_output("[bold]🔄 계획 수립 중...[/bold]\n")

        try:
            # Get project context
            context = self.file_service.get_context_for_gemini(include_tree=True)

            # Stream planning output
            full_response = ""
            async for chunk in self.planning_service.create_plan_stream(goal, context):
                self.execution_panel.write_output(chunk)
                full_response += chunk

            # Parse the plan
            plan = self.planning_service._parse_plan(full_response)

            if plan:
                goal.plan = plan
                goal.status = GoalStatus.PLANNED
                goal.add_log("planning_completed", f"{len(plan.phases)}개 Phase, {plan.total_steps}개 Step")
                self._update_goal_status()

                self.execution_panel.write_output(
                    f"\n\n[bold green]✓ 계획 수립 완료![/bold green]\n"
                    f"Phase: {len(plan.phases)}개 | Step: {plan.total_steps}개\n"
                )

                # Review the plan
                await self._review_plan(goal)
            else:
                goal.status = GoalStatus.FAILED
                goal.add_log("planning_failed", "계획 파싱 실패")
                self.status_bar.set_status("계획 수립 실패")
                self.execution_panel.write_output("\n[bold red]✗ 계획 파싱 실패[/bold red]\n")

        except Exception as e:
            goal.status = GoalStatus.FAILED
            goal.add_log("planning_error", str(e))
            self.status_bar.set_status(f"계획 수립 오류: {e}")
            self.execution_panel.write_output(f"\n[bold red]✗ 오류: {e}[/bold red]\n")

    async def _review_plan(self, goal: ProjectGoal) -> None:
        """Review and approve the execution plan."""
        result = await self.push_screen_wait(PlanReviewModal(goal))

        if result == "approve":
            goal.plan.approved = True
            goal.plan.approved_at = datetime.now()
            goal.add_log("plan_approved", "계획 승인됨")

            self.execution_panel.write_output("\n[bold green]✓ 계획이 승인되었습니다![/bold green]\n")
            self.status_bar.set_status("계획 승인됨 - 실행 시작...")

            # Start execution
            await self._execute_goal(goal)

        elif result and result.startswith("refine:"):
            feedback = result[7:]  # Remove "refine:" prefix
            goal.add_log("plan_refinement_requested", feedback)

            self.execution_panel.write_output(
                f"\n[yellow]📝 수정 요청: {feedback}[/yellow]\n"
                f"[bold]🔄 계획 수정 중...[/bold]\n"
            )

            # Refine the plan
            refined_plan = await self.planning_service.refine_plan(feedback)

            if refined_plan:
                goal.plan = refined_plan
                self.execution_panel.write_output("\n[green]✓ 계획이 수정되었습니다.[/green]\n")
                await self._review_plan(goal)  # Review again
            else:
                self.execution_panel.write_output("\n[red]✗ 계획 수정 실패[/red]\n")

        else:
            goal.status = GoalStatus.DRAFT
            goal.add_log("plan_rejected", "계획 거부됨")
            self.status_bar.set_status("계획이 거부되었습니다")

    async def _execute_goal(self, goal: ProjectGoal) -> None:
        """Execute the approved goal."""
        self.execution_panel.set_goal(goal)
        self.execution_panel.clear_output()

        self.execution_panel.write_output(
            f"[bold cyan]{'='*50}[/bold cyan]\n"
            f"[bold cyan]🚀 실행 시작: {goal.title}[/bold cyan]\n"
            f"[bold cyan]{'='*50}[/bold cyan]\n\n"
        )

        success = await self.execution_manager.execute_goal(goal)

        self._update_goal_status()

        if success:
            self.notify("🎉 목표가 성공적으로 완료되었습니다!", severity="information")
        elif goal.status == GoalStatus.PAUSED:
            self.notify("⏸️ 실행이 일시 중지되었습니다", severity="warning")
        else:
            self.notify("❌ 목표 실행이 실패했습니다", severity="error")

    # ==================== Execution Callbacks ====================

    async def _on_execution_event(self, event: ExecutionEvent, data: dict) -> None:
        """Handle execution events."""
        panel = self.execution_panel

        if event == ExecutionEvent.PHASE_STARTED:
            phase_name = data.get("phase_name", "")
            panel.show_phase_started(Phase(name=phase_name, objective=data.get("objective", "")))

        elif event == ExecutionEvent.PHASE_COMPLETED:
            phase_name = data.get("phase_name", "")
            panel.show_phase_completed(Phase(name=phase_name))

        elif event == ExecutionEvent.STEP_STARTED:
            step = ExecutionStep(
                id=data.get("step_id", ""),
                name=data.get("step_name", ""),
                instruction=data.get("instruction", "")
            )
            panel.show_step_started(step)
            panel.update_step(step)
            self.claude_panel.clear()
            self.claude_panel.write(f"[실행 중] {step.name}\n\n")

        elif event == ExecutionEvent.STEP_COMPLETED:
            step = ExecutionStep(
                id=data.get("step_id", ""),
                name=data.get("step_name", ""),
                status=StepStatus.COMPLETED
            )
            panel.show_step_completed(step)
            panel.update_step(step)
            self._update_goal_status()

        elif event == ExecutionEvent.STEP_FAILED:
            step = ExecutionStep(
                id=data.get("step_id", ""),
                name=data.get("step_name", ""),
                status=StepStatus.FAILED,
                error=data.get("error", "")
            )
            panel.show_step_failed(step, data.get("error", ""))
            panel.update_step(step)

        elif event == ExecutionEvent.STEP_WAITING_APPROVAL:
            step = ExecutionStep(
                id=data.get("step_id", ""),
                name=data.get("step_name", ""),
                instruction=data.get("instruction", ""),
                status=StepStatus.WAITING_APPROVAL
            )
            panel.show_approval_prompt(step)
            panel.update_step(step)
            self.status_bar.set_status("승인 대기 중 - Y: 승인 | N: 건너뛰기")

        elif event == ExecutionEvent.GOAL_COMPLETED:
            panel.show_goal_completed()

        elif event == ExecutionEvent.GOAL_FAILED:
            panel.show_goal_failed(data.get("error", ""))

    async def _on_execution_output(self, output: str) -> None:
        """Handle execution output."""
        self.claude_panel.write(output)

    async def _on_approval_needed(self, step: ExecutionStep) -> bool:
        """Handle approval request."""
        self._approval_step = step
        self._pending_approval = asyncio.get_event_loop().create_future()

        try:
            # Wait for user approval
            return await self._pending_approval
        finally:
            self._pending_approval = None
            self._approval_step = None

    # ==================== User Actions ====================

    async def action_approve_step(self) -> None:
        """Approve the current step."""
        if self._pending_approval and not self._pending_approval.done():
            self._pending_approval.set_result(True)
            self.status_bar.set_status("단계 승인됨")

    async def action_skip_step(self) -> None:
        """Skip the current step."""
        if self._pending_approval and not self._pending_approval.done():
            self._pending_approval.set_result(False)
            self.status_bar.set_status("단계 건너뜀")

    async def action_pause_resume(self) -> None:
        """Pause or resume execution."""
        if self._show_splash:
            return

        if self.execution_manager.is_running:
            if self.execution_manager.is_paused:
                # Resume
                if self.current_goal:
                    await self.execution_manager.resume(self.current_goal)
            else:
                # Pause
                self.execution_manager.pause()
                self.status_bar.set_status("일시 중지됨")

    async def action_cancel(self) -> None:
        """Cancel execution."""
        if self._show_splash:
            return

        if self.execution_manager.is_running:
            self.execution_manager.cancel()
            self.status_bar.set_status("실행 취소됨")

        # Also cancel pending approval
        if self._pending_approval and not self._pending_approval.done():
            self._pending_approval.set_result(False)

    @work
    async def action_switch_provider(self) -> None:
        """Switch AI planning provider."""
        if self._show_splash:
            return

        if self.execution_manager.is_running:
            self.notify("실행 중에는 Provider를 변경할 수 없습니다.", severity="warning")
            return

        result = await self.push_screen_wait(
            ProviderSelectModal(
                current_provider=self.planning_service.provider_type,
                current_model=self.planning_service.model_id,
            )
        )

        if result:
            try:
                self.planning_service.switch_provider(
                    provider_type=result["provider"],
                    model_id=result["model"],
                )
                self.notify(
                    f"Provider 변경됨: {self.planning_service.provider_name} ({self.planning_service.model_id})",
                    severity="information"
                )
                self._update_goal_status()
            except Exception as e:
                self.notify(f"Provider 변경 실패: {e}", severity="error")

    @work
    async def action_change_theme(self) -> None:
        """Change application theme."""
        if self._show_splash:
            return

        result = await self.push_screen_wait(
            ThemeSelectModal(current_theme=self._current_theme)
        )

        if result and result in THEMES:
            self._current_theme = result
            self._apply_theme(result)
            self.notify(f"테마 변경됨: {THEMES[result]['name']}", severity="information")

    def _apply_theme(self, theme_name: str) -> None:
        """Apply a theme to the application."""
        theme = THEMES.get(theme_name, THEMES["default"])

        # Update CSS variables dynamically
        self.dark = theme_name != "light"

        # Force refresh
        self.refresh(recompose=True)

    async def action_show_help(self) -> None:
        """Show help information."""
        if self._show_splash:
            return

        help_text = """
[bold]AgentJJ v2 - Goal-Based Autonomous Agent[/bold]

[yellow]워크플로우:[/yellow]
1. Ctrl+G로 프로젝트 목표 설정
2. Gemini가 실행 계획 수립
3. 계획 검토 및 승인
4. Claude가 단계별 자동 실행
5. 필요시 각 단계 승인

[yellow]단축키:[/yellow]
• Ctrl+G: 새 목표 설정
• Ctrl+P: 일시정지/재개
• Ctrl+C: 실행 취소
• Ctrl+Shift+P: AI Provider 변경
• Ctrl+T: 테마 변경
• Y: 단계 승인
• N: 단계 건너뛰기
• F1: 도움말
• Ctrl+Q: 종료
"""
        self.notify(help_text, title="도움말", severity="information", timeout=15)

    # ==================== Execution Panel Events ====================

    def on_execution_panel_step_approved(self, event: ExecutionPanel.StepApproved) -> None:
        """Handle step approval from panel."""
        asyncio.create_task(self.action_approve_step())

    def on_execution_panel_step_rejected(self, event: ExecutionPanel.StepRejected) -> None:
        """Handle step rejection from panel."""
        asyncio.create_task(self.action_skip_step())

    def on_execution_panel_execution_paused(self, event: ExecutionPanel.ExecutionPaused) -> None:
        """Handle pause from panel."""
        self.execution_manager.pause()
        self.status_bar.set_status("일시 중지됨")

    def on_execution_panel_execution_resumed(self, event: ExecutionPanel.ExecutionResumed) -> None:
        """Handle resume from panel."""
        if self.current_goal:
            asyncio.create_task(self.execution_manager.resume(self.current_goal))

    def on_execution_panel_execution_cancelled(self, event: ExecutionPanel.ExecutionCancelled) -> None:
        """Handle cancel from panel."""
        asyncio.create_task(self.action_cancel())
