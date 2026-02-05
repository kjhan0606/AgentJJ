"""Execution panel for showing goal progress."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.widgets import Static, ProgressBar, Button, RichLog
from textual.reactive import reactive
from textual.message import Message

from ..models.goal import (
    ProjectGoal, ExecutionPlan, Phase, ExecutionStep,
    GoalStatus, PhaseStatus, StepStatus
)


class ExecutionPanel(Static):
    """Panel showing execution progress and controls."""

    DEFAULT_CSS = """
    ExecutionPanel {
        width: 100%;
        height: 100%;
        border: solid $primary;
        padding: 1;
    }

    ExecutionPanel > Vertical {
        height: 100%;
    }

    ExecutionPanel #header {
        height: auto;
        background: $primary;
        padding: 0 1;
        text-align: center;
    }

    ExecutionPanel #goal-info {
        height: auto;
        padding: 1;
        background: $surface-darken-1;
        margin-bottom: 1;
    }

    ExecutionPanel #progress-section {
        height: auto;
        padding: 1;
        margin-bottom: 1;
    }

    ExecutionPanel ProgressBar {
        margin: 1 0;
    }

    ExecutionPanel #phase-info {
        height: auto;
        padding: 1;
        background: $primary-darken-3;
        margin-bottom: 1;
    }

    ExecutionPanel #step-info {
        height: auto;
        padding: 1;
        background: $secondary-darken-3;
        margin-bottom: 1;
    }

    ExecutionPanel #output-log {
        height: 1fr;
        border: solid $primary-darken-2;
    }

    ExecutionPanel #controls {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ExecutionPanel #controls Button {
        margin: 0 1;
    }

    ExecutionPanel .status-pending {
        color: $text-muted;
    }

    ExecutionPanel .status-running {
        color: $warning;
    }

    ExecutionPanel .status-completed {
        color: $success;
    }

    ExecutionPanel .status-failed {
        color: $error;
    }

    ExecutionPanel .status-waiting {
        color: $primary;
    }
    """

    class StepApproved(Message):
        """Message when a step is approved."""
        def __init__(self, step_id: str):
            self.step_id = step_id
            super().__init__()

    class StepRejected(Message):
        """Message when a step is rejected."""
        def __init__(self, step_id: str):
            self.step_id = step_id
            super().__init__()

    class ExecutionPaused(Message):
        """Message when execution is paused."""
        pass

    class ExecutionResumed(Message):
        """Message when execution is resumed."""
        pass

    class ExecutionCancelled(Message):
        """Message when execution is cancelled."""
        pass

    goal: reactive[Optional[ProjectGoal]] = reactive(None)
    current_phase: reactive[Optional[Phase]] = reactive(None)
    current_step: reactive[Optional[ExecutionStep]] = reactive(None)
    is_paused: reactive[bool] = reactive(False)

    def __init__(self, **kwargs):
        """Initialize the panel."""
        super().__init__(**kwargs)
        self._waiting_approval = False

    def compose(self) -> ComposeResult:
        """Compose the panel."""
        with Vertical():
            yield Static("🚀 실행 현황", id="header")

            yield Static("목표가 설정되지 않았습니다", id="goal-info")

            with Vertical(id="progress-section"):
                yield Static("진행률: 0%", id="progress-text")
                yield ProgressBar(total=100, show_eta=False, id="progress-bar")

            yield Static("", id="phase-info")
            yield Static("", id="step-info")

            yield RichLog(id="output-log", highlight=True, markup=True)

            with Horizontal(id="controls"):
                yield Button("⏸️ 일시정지", id="pause", variant="warning")
                yield Button("▶️ 재개", id="resume", variant="success", disabled=True)
                yield Button("⏹️ 중단", id="cancel", variant="error")
                yield Button("✅ 승인", id="approve", variant="primary", disabled=True)
                yield Button("⏭️ 건너뛰기", id="skip", variant="default", disabled=True)

    def watch_goal(self, goal: Optional[ProjectGoal]) -> None:
        """React to goal changes."""
        goal_info = self.query_one("#goal-info", Static)

        if goal:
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

            goal_info.update(
                f"[bold]{emoji} {goal.title}[/bold]\n"
                f"[dim]상태: {goal.status.value}[/dim]"
            )

            if goal.plan:
                self._update_progress(goal.plan)
        else:
            goal_info.update("목표가 설정되지 않았습니다")
            self._reset_progress()

    def watch_current_phase(self, phase: Optional[Phase]) -> None:
        """React to phase changes."""
        phase_info = self.query_one("#phase-info", Static)

        if phase:
            progress_pct = int(phase.progress * 100)
            phase_info.update(
                f"[bold]📂 현재 Phase: {phase.name}[/bold]\n"
                f"[dim]목표: {phase.objective}[/dim]\n"
                f"진행: {progress_pct}% ({len([s for s in phase.steps if s.status == StepStatus.COMPLETED])}/{len(phase.steps)})"
            )
        else:
            phase_info.update("")

    def watch_current_step(self, step: Optional[ExecutionStep]) -> None:
        """React to step changes."""
        step_info = self.query_one("#step-info", Static)
        approve_btn = self.query_one("#approve", Button)
        skip_btn = self.query_one("#skip", Button)

        if step:
            status_text = {
                StepStatus.PENDING: "[dim]대기 중[/dim]",
                StepStatus.RUNNING: "[yellow]실행 중...[/yellow]",
                StepStatus.COMPLETED: "[green]완료[/green]",
                StepStatus.FAILED: "[red]실패[/red]",
                StepStatus.SKIPPED: "[dim]건너뜀[/dim]",
                StepStatus.WAITING_APPROVAL: "[blue]승인 대기[/blue]",
            }

            step_info.update(
                f"[bold]⚡ 현재 Step: {step.name}[/bold]\n"
                f"상태: {status_text.get(step.status, step.status.value)}\n"
                f"[dim]{step.description}[/dim]"
            )

            # Enable approval buttons if waiting
            if step.status == StepStatus.WAITING_APPROVAL:
                self._waiting_approval = True
                approve_btn.disabled = False
                skip_btn.disabled = False
            else:
                self._waiting_approval = False
                approve_btn.disabled = True
                skip_btn.disabled = True
        else:
            step_info.update("")
            approve_btn.disabled = True
            skip_btn.disabled = True

    def watch_is_paused(self, paused: bool) -> None:
        """React to pause state changes."""
        pause_btn = self.query_one("#pause", Button)
        resume_btn = self.query_one("#resume", Button)

        if paused:
            pause_btn.disabled = True
            resume_btn.disabled = False
        else:
            pause_btn.disabled = False
            resume_btn.disabled = True

    def _update_progress(self, plan: ExecutionPlan) -> None:
        """Update progress display."""
        progress_text = self.query_one("#progress-text", Static)
        progress_bar = self.query_one("#progress-bar", ProgressBar)

        pct = int(plan.progress * 100)
        progress_text.update(
            f"진행률: {pct}% ({plan.completed_steps}/{plan.total_steps} steps)"
        )
        progress_bar.update(progress=pct)

    def _reset_progress(self) -> None:
        """Reset progress display."""
        self.query_one("#progress-text", Static).update("진행률: 0%")
        self.query_one("#progress-bar", ProgressBar).update(progress=0)
        self.query_one("#phase-info", Static).update("")
        self.query_one("#step-info", Static).update("")

    def write_output(self, text: str) -> None:
        """Write text to the output log."""
        log = self.query_one("#output-log", RichLog)
        log.write(text)

    def clear_output(self) -> None:
        """Clear the output log."""
        log = self.query_one("#output-log", RichLog)
        log.clear()

    def set_goal(self, goal: ProjectGoal) -> None:
        """Set the current goal."""
        self.goal = goal
        if goal.plan:
            current_phase = goal.plan.current_phase
            self.current_phase = current_phase
            if current_phase:
                self.current_step = current_phase.current_step

    def update_step(self, step: ExecutionStep) -> None:
        """Update the current step."""
        self.current_step = step

        # Also update phase if needed
        if self.goal and self.goal.plan:
            self.current_phase = self.goal.plan.current_phase
            self._update_progress(self.goal.plan)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "pause":
            self.is_paused = True
            self.post_message(self.ExecutionPaused())

        elif event.button.id == "resume":
            self.is_paused = False
            self.post_message(self.ExecutionResumed())

        elif event.button.id == "cancel":
            self.post_message(self.ExecutionCancelled())

        elif event.button.id == "approve":
            if self.current_step:
                self.post_message(self.StepApproved(self.current_step.id))

        elif event.button.id == "skip":
            if self.current_step:
                self.post_message(self.StepRejected(self.current_step.id))

    def show_approval_prompt(self, step: ExecutionStep) -> None:
        """Show approval prompt for a step."""
        self.current_step = step
        self.write_output(
            f"\n[bold blue]━━━ 승인 필요 ━━━[/bold blue]\n"
            f"[bold]{step.name}[/bold]\n"
            f"{step.description}\n\n"
            f"[yellow]지시서:[/yellow]\n{step.instruction}\n\n"
            f"[dim]✅ 승인 버튼 또는 ⏭️ 건너뛰기 버튼을 클릭하세요[/dim]\n"
        )

    def show_step_started(self, step: ExecutionStep) -> None:
        """Show step started message."""
        self.write_output(
            f"\n[bold green]▶ 실행 시작: {step.name}[/bold green]\n"
            f"[dim]{step.description}[/dim]\n"
        )

    def show_step_completed(self, step: ExecutionStep) -> None:
        """Show step completed message."""
        self.write_output(
            f"\n[bold green]✓ 완료: {step.name}[/bold green]\n"
        )

    def show_step_failed(self, step: ExecutionStep, error: str) -> None:
        """Show step failed message."""
        self.write_output(
            f"\n[bold red]✗ 실패: {step.name}[/bold red]\n"
            f"[red]오류: {error}[/red]\n"
        )

    def show_phase_started(self, phase: Phase) -> None:
        """Show phase started message."""
        self.write_output(
            f"\n[bold cyan]{'='*50}[/bold cyan]\n"
            f"[bold cyan]📂 Phase 시작: {phase.name}[/bold cyan]\n"
            f"[cyan]목표: {phase.objective}[/cyan]\n"
            f"[bold cyan]{'='*50}[/bold cyan]\n"
        )

    def show_phase_completed(self, phase: Phase) -> None:
        """Show phase completed message."""
        self.write_output(
            f"\n[bold green]✓ Phase 완료: {phase.name}[/bold green]\n"
        )

    def show_goal_completed(self) -> None:
        """Show goal completed message."""
        self.write_output(
            f"\n[bold green]{'='*50}[/bold green]\n"
            f"[bold green]🎉 목표 달성![/bold green]\n"
            f"[bold green]{'='*50}[/bold green]\n"
        )

    def show_goal_failed(self, error: str = "") -> None:
        """Show goal failed message."""
        self.write_output(
            f"\n[bold red]{'='*50}[/bold red]\n"
            f"[bold red]❌ 목표 실행 실패[/bold red]\n"
            f"[red]{error}[/red]\n"
            f"[bold red]{'='*50}[/bold red]\n"
        )
