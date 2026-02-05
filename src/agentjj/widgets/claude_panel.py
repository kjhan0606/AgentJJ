"""Claude output panel widget."""

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import RichLog, Static


class ClaudePanel(Vertical):
    """Panel for displaying Claude-code output."""

    DEFAULT_CSS = """
    ClaudePanel {
        width: 1fr;
        height: 100%;
        border: solid $primary;
        padding: 0 1;
    }

    ClaudePanel > Static {
        height: 1;
        background: $primary;
        color: $text;
        text-align: center;
        text-style: bold;
    }

    ClaudePanel > RichLog {
        height: 1fr;
        scrollbar-gutter: stable;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the panel."""
        yield Static("Claude-code 출력", id="claude-title")
        yield RichLog(id="claude-log", wrap=True, highlight=True, markup=True)

    def write(self, text: str) -> None:
        """Write text to the log."""
        log = self.query_one("#claude-log", RichLog)
        log.write(text)

    def clear(self) -> None:
        """Clear the log."""
        log = self.query_one("#claude-log", RichLog)
        log.clear()
