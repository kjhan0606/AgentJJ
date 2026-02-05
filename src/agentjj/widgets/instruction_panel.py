"""Instruction editing panel widget."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.message import Message
from textual.widgets import Button, Static, TextArea


class InstructionPanel(Vertical):
    """Panel for viewing and editing Claude-code instructions."""

    DEFAULT_CSS = """
    InstructionPanel {
        width: 1fr;
        height: 100%;
        border: solid $warning;
        padding: 0 1;
    }

    InstructionPanel > Static#instruction-title {
        height: 1;
        background: $warning;
        color: $text;
        text-align: center;
        text-style: bold;
    }

    InstructionPanel > TextArea {
        height: 1fr;
        border: solid $warning-darken-2;
    }

    InstructionPanel > TextArea.readonly {
        background: $surface-darken-1;
    }

    InstructionPanel > TextArea.editable {
        background: $surface;
        border: solid $success;
    }

    InstructionPanel > Static#instruction-hint {
        height: 1;
        color: $text-muted;
        text-align: center;
    }

    InstructionPanel > Horizontal#instruction-buttons {
        height: 3;
        align: center middle;
        margin-top: 1;
    }

    InstructionPanel > Horizontal#instruction-buttons > Button {
        margin: 0 1;
    }

    InstructionPanel > Horizontal#instruction-buttons.hidden {
        display: none;
    }

    InstructionPanel > Static#waiting-message {
        height: 100%;
        content-align: center middle;
        color: $text-muted;
    }
    """

    class InstructionSubmitted(Message):
        """Message sent when user submits an instruction."""

        def __init__(self, instruction: str, edited: bool) -> None:
            self.instruction = instruction
            self.edited = edited
            super().__init__()

    class InstructionRejected(Message):
        """Message sent when user rejects an instruction."""
        pass

    def __init__(self):
        """Initialize the panel."""
        super().__init__()
        self._original_instruction: str = ""
        self._has_instruction: bool = False

    def compose(self) -> ComposeResult:
        """Compose the panel."""
        yield Static("지시서 편집", id="instruction-title")
        yield Static("Gemini의 지시서를 기다리는 중...", id="waiting-message")
        yield TextArea("", id="instruction-editor")
        yield Static("Y: 실행 | E: 편집 모드 | N: 거부", id="instruction-hint")
        with Horizontal(id="instruction-buttons", classes="hidden"):
            yield Button("실행 (Y)", id="submit-btn", variant="success")
            yield Button("편집 (E)", id="edit-btn", variant="warning")
            yield Button("거부 (N)", id="reject-btn", variant="error")

    def on_mount(self) -> None:
        """Set up after mounting."""
        editor = self.query_one("#instruction-editor", TextArea)
        editor.display = False
        hint = self.query_one("#instruction-hint", Static)
        hint.display = False

    def set_instruction(self, instruction: str) -> None:
        """Set a new instruction for review."""
        self._original_instruction = instruction
        self._has_instruction = True

        # Hide waiting message, show editor
        self.query_one("#waiting-message", Static).display = False
        editor = self.query_one("#instruction-editor", TextArea)
        editor.display = True
        editor.text = instruction
        editor.read_only = True
        editor.remove_class("editable")
        editor.add_class("readonly")

        # Show buttons and hint
        self.query_one("#instruction-hint", Static).display = True
        buttons = self.query_one("#instruction-buttons", Horizontal)
        buttons.remove_class("hidden")

        # Reset edit button text
        self.query_one("#edit-btn", Button).label = "편집 (E)"

    def clear_instruction(self) -> None:
        """Clear the current instruction."""
        self._original_instruction = ""
        self._has_instruction = False

        # Show waiting message, hide editor
        self.query_one("#waiting-message", Static).display = True
        editor = self.query_one("#instruction-editor", TextArea)
        editor.display = False
        editor.text = ""

        # Hide buttons and hint
        self.query_one("#instruction-hint", Static).display = False
        buttons = self.query_one("#instruction-buttons", Horizontal)
        buttons.add_class("hidden")

    def get_instruction(self) -> str:
        """Get the current instruction text."""
        return self.query_one("#instruction-editor", TextArea).text

    def is_edited(self) -> bool:
        """Check if instruction was edited."""
        return self.get_instruction() != self._original_instruction

    @property
    def has_instruction(self) -> bool:
        """Check if there's an instruction to review."""
        return self._has_instruction

    def toggle_edit_mode(self) -> None:
        """Toggle between readonly and edit mode."""
        if not self._has_instruction:
            return

        editor = self.query_one("#instruction-editor", TextArea)
        edit_btn = self.query_one("#edit-btn", Button)

        if editor.read_only:
            editor.read_only = False
            editor.remove_class("readonly")
            editor.add_class("editable")
            edit_btn.label = "완료 (E)"
            editor.focus()
        else:
            editor.read_only = True
            editor.remove_class("editable")
            editor.add_class("readonly")
            edit_btn.label = "편집 (E)"

    def submit_instruction(self) -> None:
        """Submit the instruction."""
        if not self._has_instruction:
            return

        instruction = self.get_instruction()
        edited = self.is_edited()
        self.post_message(self.InstructionSubmitted(instruction, edited))

    def reject_instruction(self) -> None:
        """Reject the instruction."""
        if not self._has_instruction:
            return

        self.post_message(self.InstructionRejected())

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "submit-btn":
            self.submit_instruction()
        elif event.button.id == "edit-btn":
            self.toggle_edit_mode()
        elif event.button.id == "reject-btn":
            self.reject_instruction()
