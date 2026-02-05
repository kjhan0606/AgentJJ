"""Template selection and management modal."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static, ListView, ListItem, TextArea

from ..templates import TemplateManager, PromptTemplate


class TemplateItem(ListItem):
    """A template item in the list."""

    def __init__(self, template: PromptTemplate):
        """Initialize the template item."""
        super().__init__()
        self.template = template

    def compose(self) -> ComposeResult:
        """Compose the template item."""
        uses = f"({self.template.usage_count} uses)" if self.template.usage_count else ""
        yield Static(
            f"📑 {self.template.name} {uses}\n"
            f"   [dim]{self.template.content[:50]}...[/dim]"
        )


class TemplateModal(ModalScreen[str | None]):
    """Modal for selecting and using templates."""

    DEFAULT_CSS = """
    TemplateModal {
        align: center middle;
    }

    TemplateModal > Vertical {
        width: 80;
        height: 35;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    TemplateModal > Vertical > Static#template-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    TemplateModal > Vertical > Input#search {
        margin-bottom: 1;
    }

    TemplateModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    TemplateModal > Vertical > Horizontal#content > ListView {
        width: 1fr;
        border: solid $primary-darken-2;
    }

    TemplateModal > Vertical > Horizontal#content > Vertical#preview {
        width: 1fr;
        margin-left: 1;
        border: solid $secondary;
        padding: 1;
    }

    TemplateModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    TemplateModal Button {
        margin: 0 1;
    }

    TemplateModal ListItem {
        padding: 0 1;
    }

    TemplateModal ListItem:hover {
        background: $primary-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "use", "Use"),
    ]

    def __init__(self, template_manager: TemplateManager):
        """Initialize the modal."""
        super().__init__()
        self.template_manager = template_manager
        self.templates = template_manager.get_all()
        self.selected_template: PromptTemplate | None = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("📑 Prompt Templates", id="template-title")
            yield Input(placeholder="Search templates...", id="search")

            with Horizontal(id="content"):
                yield ListView(
                    *[TemplateItem(t) for t in self.templates],
                    id="template-list"
                )
                with Vertical(id="preview"):
                    yield Static("Select a template", id="preview-content")

            with Horizontal(id="buttons"):
                yield Button("Use Template", id="use", variant="success")
                yield Button("Cancel", id="cancel", variant="default")

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter templates based on search."""
        query = event.value
        if query:
            filtered = self.template_manager.search(query)
        else:
            filtered = self.templates

        list_view = self.query_one("#template-list", ListView)
        list_view.clear()
        for template in filtered:
            list_view.append(TemplateItem(template))

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Update preview when template is highlighted."""
        if isinstance(event.item, TemplateItem):
            self.selected_template = event.item.template
            preview = self.query_one("#preview-content", Static)
            t = self.selected_template
            preview.update(
                f"📑 {t.name}\n\n"
                f"Category: {t.category}\n"
                f"Uses: {t.usage_count}\n\n"
                f"Content:\n{t.content}"
            )

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def action_use(self) -> None:
        """Use the selected template."""
        if self.selected_template:
            self.dismiss(self.selected_template.content)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "use":
            self.action_use()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, TemplateItem):
            self.selected_template = event.item.template
            self.dismiss(self.selected_template.content)
