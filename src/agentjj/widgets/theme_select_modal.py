"""Theme selection modal."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, Grid
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Label

from ..themes import THEMES, get_theme


class ThemePreview(Static):
    """Preview box for a theme."""

    DEFAULT_CSS = """
    ThemePreview {
        width: 100%;
        height: 5;
        padding: 1;
        margin: 0 0 1 0;
        border: solid $primary;
    }

    ThemePreview:hover {
        border: double $accent;
    }

    ThemePreview.selected {
        border: double $success;
    }
    """

    def __init__(self, theme_name: str, theme_data: dict):
        super().__init__()
        self.theme_name = theme_name
        self.theme_data = theme_data

    def compose(self) -> ComposeResult:
        yield Static(self._render_preview())

    def _render_preview(self) -> str:
        t = self.theme_data
        return (
            f"[bold {t['primary']}]{t['name']}[/bold {t['primary']}] "
            f"[{t['secondary']}]●[/{t['secondary']}] "
            f"[{t['accent']}]●[/{t['accent']}] "
            f"[{t['success']}]●[/{t['success']}] "
            f"[{t['error']}]●[/{t['error']}]"
        )


class ThemeSelectModal(ModalScreen[Optional[str]]):
    """Modal for selecting a theme."""

    DEFAULT_CSS = """
    ThemeSelectModal {
        align: center middle;
    }

    ThemeSelectModal > Vertical {
        width: 60;
        height: auto;
        max-height: 35;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ThemeSelectModal > Vertical > Static#title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ThemeSelectModal .theme-grid {
        height: auto;
        max-height: 20;
        overflow-y: auto;
    }

    ThemeSelectModal .theme-btn {
        width: 100%;
        margin: 0 0 1 0;
    }

    ThemeSelectModal .theme-btn.selected {
        border: double $success;
    }

    ThemeSelectModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ThemeSelectModal Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(self, current_theme: str = "default"):
        super().__init__()
        self.current_theme = current_theme
        self.selected_theme = current_theme

    def compose(self) -> ComposeResult:
        with Vertical():
            yield Static("🎨 테마 선택", id="title")

            with Vertical(classes="theme-grid"):
                for name, data in THEMES.items():
                    btn = Button(
                        f"{data['name']} {'✓' if name == self.current_theme else ''}",
                        id=f"theme-{name}",
                        classes="theme-btn" + (" selected" if name == self.current_theme else ""),
                        variant="primary" if name == self.current_theme else "default",
                    )
                    yield btn

            with Horizontal(id="buttons"):
                yield Button("적용", id="apply", variant="success")
                yield Button("취소", id="cancel", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "apply":
            self.dismiss(self.selected_theme)
        elif event.button.id == "cancel":
            self.dismiss(None)
        elif event.button.id and event.button.id.startswith("theme-"):
            theme_name = event.button.id.replace("theme-", "")
            self.selected_theme = theme_name

            # Update button styles
            for btn in self.query(".theme-btn"):
                btn.remove_class("selected")
                btn.variant = "default"
                # Update label
                name = btn.id.replace("theme-", "")
                data = THEMES.get(name, {})
                btn.label = f"{data.get('name', name)} {'✓' if name == theme_name else ''}"

            event.button.add_class("selected")
            event.button.variant = "primary"

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)
