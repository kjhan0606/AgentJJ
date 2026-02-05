"""Command palette widget for quick actions."""

from dataclasses import dataclass
from typing import Callable, List, Optional

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.screen import ModalScreen
from textual.widgets import Input, Static, ListView, ListItem


@dataclass
class Command:
    """A command in the palette."""
    id: str
    name: str
    description: str
    shortcut: str = ""
    icon: str = ""
    category: str = "general"
    action: Optional[str] = None  # Action name to call


# Default commands
DEFAULT_COMMANDS = [
    # Basic commands
    Command("settings", "Settings", "Open settings", "Ctrl+S", "⚙️", "config"),
    Command("new_session", "New Session", "Create a new session", "Ctrl+N", "📝", "session"),
    Command("open_sessions", "Manage Sessions", "Open session manager", "Ctrl+O", "📂", "session"),
    Command("file_browser", "File Browser", "Browse and select files", "Ctrl+F", "📁", "files"),
    Command("send_dir", "Send Directory Info", "Send directory context to Gemini", "Ctrl+D", "📤", "files"),
    Command("clear_chat", "Clear Chat", "Clear conversation history", "Ctrl+L", "🗑️", "chat"),
    Command("export_log", "Export Log", "Export session to file", "Ctrl+E", "💾", "export"),
    Command("copy_output", "Copy Output", "Copy last output to clipboard", "Ctrl+Y", "📋", "clipboard"),
    Command("bookmark", "Add Bookmark", "Bookmark current conversation", "Ctrl+B", "🔖", "bookmark"),
    Command("templates", "Templates", "Open prompt templates", "Ctrl+T", "📑", "templates"),
    Command("stats", "Statistics", "View usage statistics", "", "📊", "stats"),
    Command("achievements", "Achievements", "View achievements", "", "🏆", "stats"),
    Command("theme", "Change Theme", "Select a theme", "", "🎨", "config"),
    Command("git_status", "Git Status", "View git status", "", "🌿", "git"),
    Command("git_diff", "Git Diff", "View git diff", "", "📝", "git"),
    Command("git_commit", "Git Commit", "Commit changes", "", "✅", "git"),
    Command("history", "Search History", "Search conversation history", "", "🔍", "search"),
    Command("help", "Help", "Show help", "F1", "❓", "help"),
    Command("quit", "Quit", "Exit application", "Ctrl+Q", "🚪", "app"),
    # Advanced features
    Command("image", "Attach Image", "Attach image for Gemini", "Ctrl+I", "🖼️", "advanced"),
    Command("chain", "Prompt Chain", "Execute prompt chain", "Ctrl+K", "⛓️", "advanced"),
    Command("presets", "Project Presets", "Manage project presets", "Ctrl+R", "📋", "advanced"),
    Command("ssh", "SSH Connection", "Manage SSH connections", "Ctrl+U", "🔐", "advanced"),
    Command("diff", "Diff Viewer", "Compare files", "F5", "📊", "advanced"),
    Command("vim_mode", "Toggle Vim Mode", "Enable/disable Vim keybindings", "F6", "⌨️", "advanced"),
    Command("usage", "Usage Statistics", "View token and cost statistics", "F7", "📈", "advanced"),
    Command("sound", "Toggle Sound", "Enable/disable sound notifications", "F8", "🔔", "advanced"),
    Command("layout", "Toggle Layout", "Switch between horizontal/vertical layout", "F2", "📐", "advanced"),
    Command("expand_left", "Expand Left Panel", "Increase Claude panel size", "F3", "◀️", "layout"),
    Command("expand_right", "Expand Right Panel", "Increase Gemini panel size", "F4", "▶️", "layout"),
]


class CommandItem(ListItem):
    """A command item in the list."""

    def __init__(self, command: Command):
        """Initialize the command item."""
        super().__init__()
        self.command = command

    def compose(self) -> ComposeResult:
        """Compose the command item."""
        shortcut = f"[{self.command.shortcut}]" if self.command.shortcut else ""
        yield Static(
            f"{self.command.icon} {self.command.name}  {shortcut}\n"
            f"   [dim]{self.command.description}[/dim]"
        )


class CommandPalette(ModalScreen[Optional[Command]]):
    """Command palette modal for quick actions."""

    DEFAULT_CSS = """
    CommandPalette {
        align: center top;
        padding-top: 5;
    }

    CommandPalette > Vertical {
        width: 70;
        max-height: 30;
        background: $surface;
        border: thick $primary;
    }

    CommandPalette > Vertical > Input {
        dock: top;
        margin: 1;
    }

    CommandPalette > Vertical > ListView {
        height: auto;
        max-height: 25;
        margin: 0 1 1 1;
    }

    CommandPalette > Vertical > ListView > ListItem {
        padding: 0 1;
    }

    CommandPalette > Vertical > ListView > ListItem:hover {
        background: $primary-darken-2;
    }

    CommandPalette > Vertical > ListView > ListItem.-selected {
        background: $primary;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "select", "Select"),
    ]

    def __init__(self, commands: List[Command] = None):
        """Initialize the command palette."""
        super().__init__()
        self.commands = commands or DEFAULT_COMMANDS
        self.filtered_commands = self.commands.copy()

    def compose(self) -> ComposeResult:
        """Compose the palette."""
        with Vertical():
            yield Input(placeholder="Type to search commands...", id="search-input")
            yield ListView(
                *[CommandItem(cmd) for cmd in self.filtered_commands],
                id="command-list"
            )

    def on_mount(self) -> None:
        """Focus search input on mount."""
        self.query_one("#search-input", Input).focus()

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter commands based on search."""
        query = event.value.lower()
        if query:
            self.filtered_commands = [
                cmd for cmd in self.commands
                if query in cmd.name.lower()
                or query in cmd.description.lower()
                or query in cmd.category.lower()
            ]
        else:
            self.filtered_commands = self.commands.copy()

        # Update list
        list_view = self.query_one("#command-list", ListView)
        list_view.clear()
        for cmd in self.filtered_commands:
            list_view.append(CommandItem(cmd))

    def action_cancel(self) -> None:
        """Cancel the palette."""
        self.dismiss(None)

    def action_select(self) -> None:
        """Select the current command."""
        list_view = self.query_one("#command-list", ListView)
        if list_view.highlighted_child:
            item = list_view.highlighted_child
            if isinstance(item, CommandItem):
                self.dismiss(item.command)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle command selection."""
        if isinstance(event.item, CommandItem):
            self.dismiss(event.item.command)
