"""Confirmation modal for instruction approval with edit capability."""

from textual.app import ComposeResult
from textual.containers import Center, Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static, TextArea


class ConfirmationModal(ModalScreen[tuple[bool, str]]):
    """Modal for confirming and optionally editing Claude-code instruction."""

    DEFAULT_CSS = """
    ConfirmationModal {
        align: center middle;
    }

    ConfirmationModal > Vertical {
        width: 90%;
        max-width: 120;
        height: auto;
        max-height: 85%;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ConfirmationModal > Vertical > Static#modal-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ConfirmationModal > Vertical > Static#edit-hint {
        color: $text-muted;
        text-align: center;
        margin-bottom: 1;
    }

    ConfirmationModal > Vertical > TextArea {
        width: 100%;
        height: 15;
        border: solid $primary-darken-2;
    }

    ConfirmationModal > Vertical > Center {
        height: auto;
        margin-top: 1;
    }

    ConfirmationModal > Vertical > Horizontal {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ConfirmationModal Button {
        margin: 0 1;
    }

    ConfirmationModal Button#approve {
        background: $success;
    }

    ConfirmationModal Button#reject {
        background: $error;
    }

    ConfirmationModal Button#edit-toggle {
        background: $warning;
    }
    """

    BINDINGS = [
        ("y", "approve", "승인"),
        ("n", "reject", "거부"),
        ("escape", "reject", "거부"),
        ("e", "toggle_edit", "편집"),
    ]

    def __init__(self, instruction: str):
        """Initialize the modal."""
        super().__init__()
        self.original_instruction = instruction
        self.instruction = instruction
        self.edit_mode = False

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("Claude-code 지시서 확인", id="modal-title")
            yield Static("E: 편집 모드 전환 | Y: 승인 | N: 거부", id="edit-hint")
            yield TextArea(self.instruction, id="instruction-editor")
            with Horizontal():
                yield Button("승인 (Y)", id="approve", variant="success")
                yield Button("편집 (E)", id="edit-toggle", variant="warning")
                yield Button("거부 (N)", id="reject", variant="error")

    def on_mount(self) -> None:
        """Set up the modal after mounting."""
        editor = self.query_one("#instruction-editor", TextArea)
        editor.read_only = True

    def action_approve(self) -> None:
        """Approve the instruction."""
        editor = self.query_one("#instruction-editor", TextArea)
        self.dismiss((True, editor.text))

    def action_reject(self) -> None:
        """Reject the instruction."""
        self.dismiss((False, self.instruction))

    def action_toggle_edit(self) -> None:
        """Toggle edit mode."""
        self.edit_mode = not self.edit_mode
        editor = self.query_one("#instruction-editor", TextArea)
        editor.read_only = not self.edit_mode

        edit_btn = self.query_one("#edit-toggle", Button)
        if self.edit_mode:
            edit_btn.label = "완료 (E)"
            editor.focus()
        else:
            edit_btn.label = "편집 (E)"

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "approve":
            self.action_approve()
        elif event.button.id == "reject":
            self.action_reject()
        elif event.button.id == "edit-toggle":
            self.action_toggle_edit()
