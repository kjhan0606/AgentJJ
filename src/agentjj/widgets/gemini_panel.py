"""Gemini chat panel widget with streaming support."""

from textual.app import ComposeResult
from textual.containers import Vertical, VerticalScroll
from textual.message import Message
from textual.widgets import Input, Static


class ChatMessage(Static):
    """A single chat message."""

    DEFAULT_CSS = """
    ChatMessage {
        width: 100%;
        padding: 1;
        margin-bottom: 1;
    }

    ChatMessage.user {
        background: $primary-darken-2;
        border-left: thick $primary;
    }

    ChatMessage.assistant {
        background: $surface;
        border-left: thick $secondary;
    }

    ChatMessage.claude_result {
        background: $surface-darken-1;
        border-left: thick $success;
    }

    ChatMessage.streaming {
        border-left: thick $warning;
    }
    """

    def __init__(self, content: str, role: str = "user"):
        """Initialize the chat message."""
        super().__init__(content, classes=role)
        self._role = role

    def append_content(self, text: str) -> None:
        """Append text to the message content (for streaming)."""
        current = str(self.renderable)
        self.update(current + text)

    def set_streaming(self, streaming: bool) -> None:
        """Set streaming state."""
        if streaming:
            self.add_class("streaming")
        else:
            self.remove_class("streaming")


class GeminiPanel(Vertical):
    """Panel for Gemini chat interaction with streaming support."""

    DEFAULT_CSS = """
    GeminiPanel {
        width: 1fr;
        height: 100%;
        border: solid $secondary;
        padding: 0 1;
    }

    GeminiPanel > Static#gemini-title {
        height: 1;
        background: $secondary;
        color: $text;
        text-align: center;
        text-style: bold;
    }

    GeminiPanel > VerticalScroll {
        height: 1fr;
        scrollbar-gutter: stable;
    }

    GeminiPanel > Input {
        dock: bottom;
        margin-top: 1;
    }
    """

    class RequestSubmitted(Message):
        """Message sent when user submits a request."""

        def __init__(self, request: str) -> None:
            self.request = request
            super().__init__()

    def compose(self) -> ComposeResult:
        """Compose the panel."""
        yield Static("Gemini 프롬프트", id="gemini-title")
        yield VerticalScroll(id="chat-history")
        yield Input(placeholder="요청을 입력하세요... (Enter로 제출)", id="gemini-input")

    def on_mount(self) -> None:
        """Focus the input when mounted."""
        self.query_one("#gemini-input", Input).focus()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        """Handle input submission."""
        if event.value.strip():
            self.add_message(event.value, "user")
            self.post_message(self.RequestSubmitted(event.value))
            event.input.value = ""

    def add_message(self, content: str, role: str = "user") -> ChatMessage:
        """Add a message to the chat history."""
        history = self.query_one("#chat-history", VerticalScroll)
        msg = ChatMessage(content, role)
        history.mount(msg)
        history.scroll_end(animate=False)
        return msg

    def start_streaming_message(self) -> ChatMessage:
        """Start a new streaming assistant message."""
        msg = self.add_message("", "assistant")
        msg.set_streaming(True)
        return msg

    def finish_streaming_message(self, msg: ChatMessage) -> None:
        """Finish streaming a message."""
        msg.set_streaming(False)
        history = self.query_one("#chat-history", VerticalScroll)
        history.scroll_end(animate=False)

    def clear_history(self) -> None:
        """Clear the chat history."""
        history = self.query_one("#chat-history", VerticalScroll)
        history.remove_children()

    def set_input_disabled(self, disabled: bool) -> None:
        """Enable or disable the input."""
        self.query_one("#gemini-input", Input).disabled = disabled

    def focus_input(self) -> None:
        """Focus the input field."""
        self.query_one("#gemini-input", Input).focus()

    def set_input_value(self, value: str) -> None:
        """Set the input field value."""
        input_widget = self.query_one("#gemini-input", Input)
        input_widget.value = value
        input_widget.focus()
