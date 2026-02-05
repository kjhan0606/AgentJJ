"""Plan review modal for approving execution plans."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Tree, TextArea, Label, Collapsible
from textual.widgets.tree import TreeNode

from ..models.goal import ProjectGoal, ExecutionPlan, Phase, ExecutionStep


class PlanReviewModal(ModalScreen[Optional[str]]):
    """Modal for reviewing and approving execution plans."""

    DEFAULT_CSS = """
    PlanReviewModal {
        align: center middle;
    }

    PlanReviewModal > Vertical {
        width: 100;
        height: 45;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    PlanReviewModal > Vertical > Static#review-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    PlanReviewModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    PlanReviewModal > Vertical > Horizontal#content > Vertical#plan-tree {
        width: 1fr;
        border: solid $secondary;
        padding: 1;
    }

    PlanReviewModal > Vertical > Horizontal#content > Vertical#detail-panel {
        width: 1fr;
        margin-left: 1;
        border: solid $primary-darken-2;
        padding: 1;
    }

    PlanReviewModal Tree {
        height: 1fr;
    }

    PlanReviewModal #detail-content {
        height: 1fr;
    }

    PlanReviewModal #summary-text {
        height: auto;
        margin-bottom: 1;
        padding: 1;
        background: $primary-darken-3;
    }

    PlanReviewModal > Vertical > Horizontal#stats {
        height: auto;
        margin-top: 1;
        padding: 1;
        background: $primary-darken-3;
    }

    PlanReviewModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    PlanReviewModal Button {
        margin: 0 1;
    }

    PlanReviewModal #feedback-area {
        height: 3;
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("y", "approve", "Approve"),
        ("r", "refine", "Request Changes"),
    ]

    def __init__(self, goal: ProjectGoal):
        """Initialize the modal.

        Args:
            goal: The goal with plan to review
        """
        super().__init__()
        self.goal = goal
        self.plan = goal.plan
        self._selected_step: Optional[ExecutionStep] = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("📋 실행 계획 검토", id="review-title")

            # Summary
            if self.plan:
                yield Static(
                    f"[bold]요약:[/bold] {self.plan.summary}",
                    id="summary-text"
                )

            with Horizontal(id="content"):
                # Plan tree
                with Vertical(id="plan-tree"):
                    yield Static("[bold]계획 구조[/bold]")
                    tree: Tree[dict] = Tree("📁 " + self.goal.title, id="plan-tree-view")
                    tree.root.expand()
                    self._build_tree(tree.root)
                    yield tree

                # Detail panel
                with Vertical(id="detail-panel"):
                    yield Static("[bold]상세 정보[/bold]")
                    yield Static("항목을 선택하면 상세 정보가 표시됩니다.", id="detail-content")

            # Stats
            if self.plan:
                with Horizontal(id="stats"):
                    yield Static(
                        f"📊 총 {len(self.plan.phases)}개 Phase | "
                        f"{self.plan.total_steps}개 Step"
                    )

            # Feedback input
            yield Label("수정 요청 (선택사항)")
            yield TextArea(id="feedback-area", text="")

            # Buttons
            with Horizontal(id="buttons"):
                yield Button("✅ 계획 승인", id="approve", variant="success")
                yield Button("✏️ 수정 요청", id="refine", variant="warning")
                yield Button("❌ 취소", id="cancel", variant="error")

    def _build_tree(self, root: TreeNode) -> None:
        """Build the plan tree structure."""
        if not self.plan:
            return

        for phase in self.plan.phases:
            phase_node = root.add(
                f"📂 {phase.name}",
                data={"type": "phase", "phase": phase}
            )

            for step in phase.steps:
                approval_icon = "🔒" if step.requires_approval else "🔓"
                phase_node.add(
                    f"{approval_icon} {step.name}",
                    data={"type": "step", "step": step, "phase": phase}
                )

            phase_node.expand()

    def on_tree_node_selected(self, event: Tree.NodeSelected) -> None:
        """Handle tree node selection."""
        node_data = event.node.data
        if not node_data:
            return

        detail = self.query_one("#detail-content", Static)

        if node_data.get("type") == "phase":
            phase: Phase = node_data["phase"]
            detail.update(
                f"[bold]Phase: {phase.name}[/bold]\n\n"
                f"[yellow]목표:[/yellow] {phase.objective}\n\n"
                f"[yellow]설명:[/yellow] {phase.description}\n\n"
                f"[yellow]단계 수:[/yellow] {len(phase.steps)}개"
            )

        elif node_data.get("type") == "step":
            step: ExecutionStep = node_data["step"]
            self._selected_step = step
            approval = "필요" if step.requires_approval else "자동 실행"
            detail.update(
                f"[bold]Step: {step.name}[/bold]\n\n"
                f"[yellow]설명:[/yellow] {step.description}\n\n"
                f"[yellow]승인:[/yellow] {approval}\n\n"
                f"[yellow]지시서:[/yellow]\n{step.instruction}"
            )

    def action_cancel(self) -> None:
        """Cancel review."""
        self.dismiss(None)

    def action_approve(self) -> None:
        """Approve the plan."""
        self.dismiss("approve")

    def action_refine(self) -> None:
        """Request plan refinement."""
        feedback = self.query_one("#feedback-area", TextArea).text.strip()
        if feedback:
            self.dismiss(f"refine:{feedback}")
        else:
            self.notify("수정 요청 내용을 입력해주세요", severity="warning")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "approve":
            self.action_approve()
        elif event.button.id == "refine":
            self.action_refine()
        elif event.button.id == "cancel":
            self.dismiss(None)
