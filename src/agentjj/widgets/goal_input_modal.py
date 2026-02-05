"""Goal input modal for setting project objectives."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Input, TextArea, Label

from ..models.goal import ProjectGoal


class GoalInputModal(ModalScreen[Optional[ProjectGoal]]):
    """Modal for inputting project goals."""

    DEFAULT_CSS = """
    GoalInputModal {
        align: center middle;
    }

    GoalInputModal > Vertical {
        width: 90;
        height: 40;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    GoalInputModal > Vertical > Static#goal-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    GoalInputModal > Vertical > VerticalScroll {
        height: 1fr;
    }

    GoalInputModal Label {
        margin-top: 1;
        margin-bottom: 0;
        text-style: bold;
    }

    GoalInputModal Input {
        margin-bottom: 1;
    }

    GoalInputModal TextArea {
        height: 5;
        margin-bottom: 1;
    }

    GoalInputModal #description-area {
        height: 6;
    }

    GoalInputModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    GoalInputModal Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("ctrl+enter", "submit", "Submit"),
    ]

    def __init__(self, existing_goal: Optional[ProjectGoal] = None):
        """Initialize the modal.

        Args:
            existing_goal: Optional existing goal to edit
        """
        super().__init__()
        self.existing_goal = existing_goal

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("🎯 프로젝트 목표 설정", id="goal-title")

            with VerticalScroll():
                yield Label("목표 제목")
                yield Input(
                    placeholder="예: React 기반 할일 관리 앱 만들기",
                    id="title-input",
                    value=self.existing_goal.title if self.existing_goal else ""
                )

                yield Label("상세 설명")
                yield TextArea(
                    id="description-area",
                    text=self.existing_goal.description if self.existing_goal else ""
                )
                yield Static("[dim]무엇을 만들고 싶은지 구체적으로 설명해주세요[/dim]")

                yield Label("제약사항 (선택, 한 줄에 하나씩)")
                yield TextArea(
                    id="constraints-area",
                    text="\n".join(self.existing_goal.constraints) if self.existing_goal else ""
                )
                yield Static("[dim]예: TypeScript 사용, 외부 라이브러리 최소화[/dim]")

                yield Label("성공 기준 (선택, 한 줄에 하나씩)")
                yield TextArea(
                    id="criteria-area",
                    text="\n".join(self.existing_goal.success_criteria) if self.existing_goal else ""
                )
                yield Static("[dim]예: 할일 추가/삭제/완료 기능, 로컬 저장[/dim]")

                yield Label("추가 컨텍스트 (선택)")
                yield TextArea(
                    id="context-area",
                    text=self.existing_goal.context if self.existing_goal else ""
                )
                yield Static("[dim]기존 코드, 참고 자료 등[/dim]")

            with Horizontal(id="buttons"):
                yield Button("계획 생성", id="submit", variant="success")
                yield Button("취소", id="cancel", variant="default")

    def on_mount(self) -> None:
        """Focus the title input on mount."""
        self.query_one("#title-input", Input).focus()

    def action_cancel(self) -> None:
        """Cancel input."""
        self.dismiss(None)

    def action_submit(self) -> None:
        """Submit the goal."""
        self._submit_goal()

    def _submit_goal(self) -> None:
        """Create and submit the goal."""
        title = self.query_one("#title-input", Input).value.strip()
        description = self.query_one("#description-area", TextArea).text.strip()
        constraints_text = self.query_one("#constraints-area", TextArea).text.strip()
        criteria_text = self.query_one("#criteria-area", TextArea).text.strip()
        context = self.query_one("#context-area", TextArea).text.strip()

        if not title:
            self.notify("목표 제목을 입력해주세요", severity="error")
            return

        if not description:
            self.notify("상세 설명을 입력해주세요", severity="error")
            return

        # Parse constraints and criteria
        constraints = [c.strip() for c in constraints_text.split("\n") if c.strip()]
        criteria = [c.strip() for c in criteria_text.split("\n") if c.strip()]

        if self.existing_goal:
            goal = self.existing_goal
            goal.title = title
            goal.description = description
            goal.constraints = constraints
            goal.success_criteria = criteria
            goal.context = context
        else:
            goal = ProjectGoal(
                title=title,
                description=description,
                constraints=constraints,
                success_criteria=criteria,
                context=context,
            )

        self.dismiss(goal)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "submit":
            self._submit_goal()
        elif event.button.id == "cancel":
            self.dismiss(None)
