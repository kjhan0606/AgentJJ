"""Status bar widget with spinner support."""

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Static, LoadingIndicator


class StatusBar(Horizontal):
    """Status bar at the bottom of the application."""

    DEFAULT_CSS = """
    StatusBar {
        dock: bottom;
        height: 1;
        background: $primary-darken-3;
        padding: 0 1;
    }

    StatusBar > LoadingIndicator {
        width: 3;
        height: 1;
        display: none;
    }

    StatusBar > LoadingIndicator.visible {
        display: block;
    }

    StatusBar > Static#status-message {
        width: 1fr;
        content-align: left middle;
    }

    StatusBar > Static#model-info {
        width: auto;
        color: $text-muted;
        margin-right: 2;
    }

    StatusBar > Static#workdir-info {
        width: auto;
        color: $text-muted;
        margin-right: 2;
    }

    StatusBar > Static#key-hints {
        width: auto;
        content-align: right middle;
        color: $text-muted;
    }
    """

    def compose(self) -> ComposeResult:
        """Compose the status bar."""
        yield LoadingIndicator(id="spinner")
        yield Static("준비", id="status-message")
        yield Static("", id="model-info")
        yield Static("", id="workdir-info")
        yield Static("Ctrl+C: 취소 | Ctrl+Q: 종료", id="key-hints")

    def set_status(self, message: str, show_spinner: bool = False) -> None:
        """Set the status message and optionally show spinner."""
        self.query_one("#status-message", Static).update(message)
        spinner = self.query_one("#spinner", LoadingIndicator)
        if show_spinner:
            spinner.add_class("visible")
        else:
            spinner.remove_class("visible")

    def set_model_info(self, model: str) -> None:
        """Set the model information display."""
        short_model = model.replace("gemini-", "").replace("-", " ").title()
        self.query_one("#model-info", Static).update(f"[{short_model}]")

    def set_workdir_info(self, workdir: str) -> None:
        """Set the working directory display."""
        # Shorten if too long
        if len(workdir) > 30:
            workdir = "..." + workdir[-27:]
        self.query_one("#workdir-info", Static).update(f"📁 {workdir}")

    def update_key_hints(self, hints: str) -> None:
        """Update the key hints display."""
        self.query_one("#key-hints", Static).update(hints)
