"""Diff viewer modal widget."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static, TabbedContent, TabPane

from ..diff_viewer import DiffGenerator, DiffFormatter, FileDiff, DiffLineType


class DiffLine(Static):
    """A styled diff line."""

    DEFAULT_CSS = """
    DiffLine {
        width: 100%;
        height: auto;
    }

    DiffLine.added {
        background: $success 20%;
        color: $success-lighten-2;
    }

    DiffLine.removed {
        background: $error 20%;
        color: $error-lighten-2;
    }

    DiffLine.context {
        color: $text-muted;
    }

    DiffLine.hunk {
        background: $primary 20%;
        color: $primary-lighten-2;
        text-style: bold;
    }
    """

    def __init__(self, content: str, line_type: str):
        """Initialize the diff line."""
        super().__init__(content, classes=line_type)


class DiffModal(ModalScreen[None]):
    """Modal for viewing file diffs."""

    DEFAULT_CSS = """
    DiffModal {
        align: center middle;
    }

    DiffModal > Vertical {
        width: 90%;
        height: 85%;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    DiffModal > Vertical > Static#diff-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    DiffModal > Vertical > Horizontal#diff-stats {
        height: auto;
        margin-bottom: 1;
    }

    DiffModal > Vertical > VerticalScroll {
        height: 1fr;
        border: solid $primary-darken-2;
    }

    DiffModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    DiffModal Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "close", "Close"),
        ("q", "close", "Close"),
    ]

    def __init__(
        self,
        old_content: str,
        new_content: str,
        old_label: str = "Original",
        new_label: str = "Modified"
    ):
        """Initialize the modal."""
        super().__init__()
        self.old_content = old_content
        self.new_content = new_content
        self.old_label = old_label
        self.new_label = new_label

        # Generate diff
        generator = DiffGenerator()
        self.diff = generator.generate_diff(
            old_content, new_content, old_label, new_label
        )

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static(f"📝 Diff: {self.old_label} → {self.new_label}", id="diff-title")

            with Horizontal(id="diff-stats"):
                yield Static(
                    f"[green]+{self.diff.additions}[/green] "
                    f"[red]-{self.diff.deletions}[/red] lines changed"
                )

            with VerticalScroll():
                # Render diff lines
                for hunk in self.diff.hunks:
                    for line in hunk.lines:
                        if line.type == DiffLineType.HUNK:
                            yield DiffLine(line.content, "hunk")
                        elif line.type == DiffLineType.ADDED:
                            yield DiffLine(f"+ {line.content}", "added")
                        elif line.type == DiffLineType.REMOVED:
                            yield DiffLine(f"- {line.content}", "removed")
                        else:
                            yield DiffLine(f"  {line.content}", "context")

            with Horizontal(id="buttons"):
                yield Button("Close", id="close", variant="primary")

    def action_close(self) -> None:
        """Close the modal."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button press."""
        if event.button.id == "close":
            self.dismiss(None)
