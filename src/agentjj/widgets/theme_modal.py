"""Theme selection modal."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Static, ListView, ListItem

from ..themes import THEMES, get_theme_names


class ThemeItem(ListItem):
    """A theme item in the list."""

    def __init__(self, theme_name: str, theme_data: dict):
        """Initialize the theme item."""
        super().__init__()
        self.theme_name = theme_name
        self.theme_data = theme_data

    def compose(self) -> ComposeResult:
        """Compose the theme item."""
        # Create color preview
        colors = f"[{self.theme_data['primary']}]█[/][{self.theme_data['secondary']}]█[/][{self.theme_data['accent']}]█[/][{self.theme_data['success']}]█[/][{self.theme_data['error']}]█[/]"
        yield Static(f"{self.theme_data['name']}  {colors}")


class ThemeModal(ModalScreen[str | None]):
    """Modal for selecting a theme."""

    DEFAULT_CSS = """
    ThemeModal {
        align: center middle;
    }

    ThemeModal > Vertical {
        width: 50;
        height: auto;
        max-height: 25;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ThemeModal > Vertical > Static#theme-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ThemeModal > Vertical > ListView {
        height: auto;
        max-height: 15;
        border: solid $primary-darken-2;
        margin-bottom: 1;
    }

    ThemeModal > Vertical > ListView > ListItem {
        padding: 0 1;
    }

    ThemeModal > Vertical > ListView > ListItem:hover {
        background: $primary-darken-2;
    }

    ThemeModal > Vertical > Horizontal {
        height: auto;
        align: center middle;
    }

    ThemeModal Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "select", "Select"),
    ]

    def __init__(self, current_theme: str = "default"):
        """Initialize the modal."""
        super().__init__()
        self.current_theme = current_theme

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("🎨 Select Theme", id="theme-title")
            yield ListView(
                *[ThemeItem(name, THEMES[name]) for name in get_theme_names()],
                id="theme-list"
            )
            with Horizontal():
                yield Button("Select", id="select", variant="success")
                yield Button("Cancel", id="cancel", variant="default")

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def action_select(self) -> None:
        """Select the current theme."""
        list_view = self.query_one("#theme-list", ListView)
        if list_view.highlighted_child:
            item = list_view.highlighted_child
            if isinstance(item, ThemeItem):
                self.dismiss(item.theme_name)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "select":
            self.action_select()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, ThemeItem):
            self.dismiss(event.item.theme_name)
