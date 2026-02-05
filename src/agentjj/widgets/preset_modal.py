"""Project preset modal widget."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static, ListView, ListItem, Input, Select

from ..project_presets import PresetManager, ProjectPreset, PROJECT_TYPE_CONFIGS


class PresetItem(ListItem):
    """A preset item in the list."""

    def __init__(self, preset: ProjectPreset):
        """Initialize the preset item."""
        super().__init__()
        self.preset = preset

    def compose(self) -> ComposeResult:
        """Compose the preset item."""
        last_used = preset.last_used.strftime("%Y-%m-%d") if (preset := self.preset).last_used else "Never"

        yield Static(
            f"📁 {self.preset.name}\n"
            f"   [dim]{self.preset.path}[/dim]\n"
            f"   [dim]Last used: {last_used}[/dim]"
        )


class PresetModal(ModalScreen[Optional[ProjectPreset]]):
    """Modal for managing project presets."""

    DEFAULT_CSS = """
    PresetModal {
        align: center middle;
    }

    PresetModal > Vertical {
        width: 80;
        height: 40;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    PresetModal > Vertical > Static#preset-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    PresetModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    PresetModal > Vertical > Horizontal#content > Vertical#list-panel {
        width: 1fr;
    }

    PresetModal > Vertical > Horizontal#content > Vertical#list-panel > ListView {
        height: 1fr;
        border: solid $primary-darken-2;
    }

    PresetModal > Vertical > Horizontal#content > Vertical#preview {
        width: 1fr;
        margin-left: 1;
        border: solid $secondary;
        padding: 1;
    }

    PresetModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    PresetModal Button {
        margin: 0 1;
    }

    PresetModal ListItem {
        padding: 0 1;
    }

    PresetModal ListItem:hover {
        background: $primary-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "select", "Select"),
        ("n", "new_preset", "New"),
        ("delete", "delete_preset", "Delete"),
    ]

    def __init__(self, preset_manager: PresetManager, current_path: str = ""):
        """Initialize the modal."""
        super().__init__()
        self.preset_manager = preset_manager
        self.current_path = current_path
        self.selected_preset: Optional[ProjectPreset] = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        presets = self.preset_manager.get_all_presets()

        with Vertical():
            yield Static("📁 Project Presets", id="preset-title")

            with Horizontal(id="content"):
                with Vertical(id="list-panel"):
                    yield Static("[bold]Saved Presets[/bold]")
                    yield ListView(
                        *[PresetItem(p) for p in presets],
                        id="preset-list"
                    )

                with Vertical(id="preview"):
                    yield Static("Select a preset", id="preview-content")

            with Horizontal(id="buttons"):
                yield Button("Use Preset", id="use", variant="success")
                yield Button("Create New", id="new", variant="primary")
                yield Button("Delete", id="delete", variant="error")
                yield Button("Cancel", id="cancel", variant="default")

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Update preview when preset is highlighted."""
        if isinstance(event.item, PresetItem):
            self.selected_preset = event.item.preset
            preview = self.query_one("#preview-content", Static)
            p = self.selected_preset

            ignore = ", ".join(p.ignore_patterns[:5])
            if len(p.ignore_patterns) > 5:
                ignore += f" (+{len(p.ignore_patterns) - 5} more)"

            auto_load = ", ".join(p.auto_load_files[:3])
            if len(p.auto_load_files) > 3:
                auto_load += f" (+{len(p.auto_load_files) - 3} more)"

            preview.update(
                f"[bold]{p.name}[/bold]\n\n"
                f"Path: {p.path}\n"
                f"Model: {p.gemini_model}\n"
                f"File Mode: {p.file_request_mode}\n\n"
                f"Ignore: {ignore or 'None'}\n"
                f"Auto-load: {auto_load or 'None'}\n\n"
                f"Custom prompt: {'Yes' if p.custom_system_prompt else 'No'}"
            )

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def action_select(self) -> None:
        """Select the current preset."""
        if self.selected_preset:
            self.dismiss(self.selected_preset)

    async def action_new_preset(self) -> None:
        """Create a new preset from current path."""
        if self.current_path:
            preset = self.preset_manager.auto_create_preset(self.current_path)
            self._refresh_list()
            self.notify(f"Created preset: {preset.name}")

    def action_delete_preset(self) -> None:
        """Delete the selected preset."""
        if self.selected_preset:
            self.preset_manager.delete_preset(self.selected_preset.id)
            self._refresh_list()
            self.selected_preset = None

    def _refresh_list(self) -> None:
        """Refresh the preset list."""
        list_view = self.query_one("#preset-list", ListView)
        list_view.clear()
        for preset in self.preset_manager.get_all_presets():
            list_view.append(PresetItem(preset))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "use":
            self.action_select()
        elif event.button.id == "new":
            # Run async action
            self.run_worker(self.action_new_preset())
        elif event.button.id == "delete":
            self.action_delete_preset()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, PresetItem):
            self.selected_preset = event.item.preset
            self.dismiss(self.selected_preset)
