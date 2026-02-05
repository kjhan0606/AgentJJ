"""Git integration modal."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static, ListView, ListItem, TabbedContent, TabPane, TextArea

from ..services.git_service import GitService, GitStatus, GitCommit


class FileItem(ListItem):
    """A file item in the git status list."""

    def __init__(self, file_path: str, status: str):
        """Initialize the file item."""
        super().__init__()
        self.file_path = file_path
        self.status = status

    def compose(self) -> ComposeResult:
        """Compose the file item."""
        icon = {
            "staged": "✅",
            "modified": "📝",
            "untracked": "❓",
        }.get(self.status, "📄")
        yield Static(f"{icon} {self.file_path}")


class CommitItem(ListItem):
    """A commit item in the list."""

    def __init__(self, commit: GitCommit):
        """Initialize the commit item."""
        super().__init__()
        self.commit = commit

    def compose(self) -> ComposeResult:
        """Compose the commit item."""
        date = self.commit.date.strftime("%Y-%m-%d %H:%M")
        yield Static(
            f"[yellow]{self.commit.sha}[/yellow] {self.commit.message}\n"
            f"   [dim]{self.commit.author} • {date}[/dim]"
        )


class GitModal(ModalScreen[str | None]):
    """Modal for Git operations."""

    DEFAULT_CSS = """
    GitModal {
        align: center middle;
    }

    GitModal > Vertical {
        width: 90;
        height: 40;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    GitModal > Vertical > Static#git-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    GitModal > Vertical > TabbedContent {
        height: 1fr;
    }

    GitModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    GitModal Button {
        margin: 0 1;
    }

    GitModal ListView {
        height: auto;
        max-height: 15;
        border: solid $primary-darken-2;
    }

    GitModal ListItem {
        padding: 0 1;
    }

    GitModal ListItem:hover {
        background: $primary-darken-2;
    }

    GitModal TextArea {
        height: 1fr;
    }

    GitModal .diff-view {
        height: 1fr;
        border: solid $secondary;
        padding: 1;
    }

    GitModal Input#commit-message {
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("escape", "close", "Close"),
    ]

    def __init__(self, git_service: GitService):
        """Initialize the modal."""
        super().__init__()
        self.git_service = git_service

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        status = self.git_service.get_status()
        commits = self.git_service.get_recent_commits(10)

        with Vertical():
            branch_info = f"🌿 Git - {status.branch}" if status.is_repo else "📁 Not a Git Repository"
            yield Static(branch_info, id="git-title")

            with TabbedContent():
                with TabPane("Status", id="status-tab"):
                    if status.is_repo:
                        yield Static(self.git_service.get_status_summary())

                        if status.staged:
                            yield Static("\n[bold]Staged Files:[/bold]")
                            yield ListView(
                                *[FileItem(f, "staged") for f in status.staged],
                                id="staged-list"
                            )

                        if status.modified:
                            yield Static("\n[bold]Modified Files:[/bold]")
                            yield ListView(
                                *[FileItem(f, "modified") for f in status.modified],
                                id="modified-list"
                            )

                        if status.untracked:
                            yield Static("\n[bold]Untracked Files:[/bold]")
                            yield ListView(
                                *[FileItem(f, "untracked") for f in status.untracked],
                                id="untracked-list"
                            )
                    else:
                        yield Static("This directory is not a Git repository.")

                with TabPane("Diff", id="diff-tab"):
                    diff = self.git_service.get_diff()
                    if diff:
                        yield VerticalScroll(
                            Static(self._colorize_diff(diff)),
                            classes="diff-view"
                        )
                    else:
                        yield Static("No changes to display.")

                with TabPane("History", id="history-tab"):
                    if commits:
                        yield ListView(
                            *[CommitItem(c) for c in commits],
                            id="commit-list"
                        )
                    else:
                        yield Static("No commits found.")

                with TabPane("Commit", id="commit-tab"):
                    if status.is_repo and status.has_changes:
                        yield Static("Stage files and enter commit message:")
                        yield Button("Stage All", id="stage-all", variant="primary")
                        yield Input(placeholder="Enter commit message...", id="commit-message")
                        yield Button("Commit", id="commit", variant="success")
                    else:
                        yield Static("Nothing to commit.")

            with Horizontal(id="buttons"):
                yield Button("Close", id="close", variant="default")

    def _colorize_diff(self, diff: str) -> str:
        """Add colors to diff output."""
        lines = []
        for line in diff.split("\n"):
            if line.startswith("+") and not line.startswith("+++"):
                lines.append(f"[green]{line}[/green]")
            elif line.startswith("-") and not line.startswith("---"):
                lines.append(f"[red]{line}[/red]")
            elif line.startswith("@@"):
                lines.append(f"[cyan]{line}[/cyan]")
            elif line.startswith("diff ") or line.startswith("index "):
                lines.append(f"[bold]{line}[/bold]")
            else:
                lines.append(line)
        return "\n".join(lines)

    def action_close(self) -> None:
        """Close the modal."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "close":
            self.dismiss(None)
        elif event.button.id == "stage-all":
            if self.git_service.stage_all():
                self.notify("All changes staged", severity="information")
                self._refresh_status()
        elif event.button.id == "commit":
            message_input = self.query_one("#commit-message", Input)
            message = message_input.value.strip()
            if message:
                success, result = self.git_service.commit(message)
                if success:
                    self.notify(f"Committed: {result}", severity="information")
                    message_input.value = ""
                    self._refresh_status()
                else:
                    self.notify(f"Commit failed: {result}", severity="error")
            else:
                self.notify("Please enter a commit message", severity="warning")

    def _refresh_status(self) -> None:
        """Refresh the git status display."""
        # Note: Full refresh would require rebuilding the UI
        # For now, just notify the user
        self.notify("Status updated - reopen modal to see changes", severity="information")
