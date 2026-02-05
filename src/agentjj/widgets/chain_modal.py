"""Prompt chain modal widget."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static, ListView, ListItem, Input, ProgressBar

from ..prompt_chain import (
    ChainManager, PromptChain, ChainStep, ChainStepStatus,
    CHAIN_TEMPLATES
)


class ChainStepItem(ListItem):
    """A step item in the chain list."""

    def __init__(self, step: ChainStep, index: int):
        """Initialize the step item."""
        super().__init__()
        self.step = step
        self.index = index

    def compose(self) -> ComposeResult:
        """Compose the step item."""
        status_icons = {
            ChainStepStatus.PENDING: "⏳",
            ChainStepStatus.RUNNING: "🔄",
            ChainStepStatus.COMPLETED: "✅",
            ChainStepStatus.FAILED: "❌",
            ChainStepStatus.SKIPPED: "⏭️",
        }
        icon = status_icons.get(self.step.status, "⏳")
        description = self.step.description or self.step.prompt[:30]

        yield Static(f"{icon} Step {self.index + 1}: {description}")


class ChainTemplateItem(ListItem):
    """A template item in the list."""

    def __init__(self, template: PromptChain):
        """Initialize the template item."""
        super().__init__()
        self.template = template

    def compose(self) -> ComposeResult:
        """Compose the template item."""
        yield Static(
            f"📋 {self.template.name}\n"
            f"   [dim]{self.template.description}[/dim]\n"
            f"   [dim]{len(self.template.steps)} steps[/dim]"
        )


class ChainModal(ModalScreen[Optional[PromptChain]]):
    """Modal for managing prompt chains."""

    DEFAULT_CSS = """
    ChainModal {
        align: center middle;
    }

    ChainModal > Vertical {
        width: 80;
        height: 40;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ChainModal > Vertical > Static#chain-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ChainModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    ChainModal > Vertical > Horizontal#content > Vertical {
        width: 1fr;
    }

    ChainModal > Vertical > Horizontal#content > Vertical > ListView {
        height: 1fr;
        border: solid $primary-darken-2;
    }

    ChainModal > Vertical > Horizontal#content > Vertical#preview {
        margin-left: 1;
        border: solid $secondary;
        padding: 1;
    }

    ChainModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ChainModal Button {
        margin: 0 1;
    }

    ChainModal ListItem {
        padding: 0 1;
    }

    ChainModal ListItem:hover {
        background: $primary-darken-2;
    }

    ChainModal ProgressBar {
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "select", "Select"),
    ]

    def __init__(self, chain_manager: ChainManager):
        """Initialize the modal."""
        super().__init__()
        self.chain_manager = chain_manager
        self.selected_template: Optional[PromptChain] = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        templates = list(CHAIN_TEMPLATES.values())

        with Vertical():
            yield Static("🔗 Prompt Chains", id="chain-title")

            with Horizontal(id="content"):
                with Vertical():
                    yield Static("[bold]Templates[/bold]")
                    yield ListView(
                        *[ChainTemplateItem(t) for t in templates],
                        id="template-list"
                    )

                with Vertical(id="preview"):
                    yield Static("Select a template", id="preview-content")

            with Horizontal(id="buttons"):
                yield Button("Use Template", id="use", variant="success")
                yield Button("Cancel", id="cancel", variant="default")

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Update preview when template is highlighted."""
        if isinstance(event.item, ChainTemplateItem):
            self.selected_template = event.item.template
            preview = self.query_one("#preview-content", Static)

            steps_preview = "\n".join(
                f"  {i+1}. {s.description or s.prompt[:30]}"
                for i, s in enumerate(self.selected_template.steps)
            )

            preview.update(
                f"[bold]{self.selected_template.name}[/bold]\n\n"
                f"{self.selected_template.description}\n\n"
                f"[bold]Steps:[/bold]\n{steps_preview}\n\n"
                f"[dim]Variables needed: Check prompt placeholders[/dim]"
            )

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def action_select(self) -> None:
        """Select the current template."""
        if self.selected_template:
            self.dismiss(self.selected_template)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "use":
            self.action_select()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, ChainTemplateItem):
            self.selected_template = event.item.template
            self.dismiss(self.selected_template)


class ChainProgressModal(ModalScreen[None]):
    """Modal showing chain execution progress."""

    DEFAULT_CSS = """
    ChainProgressModal {
        align: center middle;
    }

    ChainProgressModal > Vertical {
        width: 60;
        height: auto;
        max-height: 30;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ChainProgressModal > Vertical > Static#progress-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ChainProgressModal > Vertical > ListView {
        height: auto;
        max-height: 15;
        border: solid $primary-darken-2;
        margin-bottom: 1;
    }

    ChainProgressModal > Vertical > ProgressBar {
        margin-bottom: 1;
    }

    ChainProgressModal > Vertical > Horizontal {
        height: auto;
        align: center middle;
    }

    ChainProgressModal Button {
        margin: 0 1;
    }
    """

    def __init__(self, chain: PromptChain):
        """Initialize the modal."""
        super().__init__()
        self.chain = chain

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static(f"🔗 {self.chain.name}", id="progress-title")

            yield ListView(
                *[ChainStepItem(s, i) for i, s in enumerate(self.chain.steps)],
                id="step-list"
            )

            yield ProgressBar(total=100, show_eta=False)

            with Horizontal():
                yield Button("Pause", id="pause", variant="warning")
                yield Button("Cancel", id="cancel", variant="error")

    def update_progress(self) -> None:
        """Update the progress display."""
        progress = self.chain.progress
        progress_bar = self.query_one(ProgressBar)
        progress_bar.progress = progress

        # Refresh step list
        list_view = self.query_one("#step-list", ListView)
        list_view.clear()
        for i, step in enumerate(self.chain.steps):
            list_view.append(ChainStepItem(step, i))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "cancel":
            self.dismiss(None)
        elif event.button.id == "pause":
            # Toggle pause state
            button = event.button
            if button.label.plain == "Pause":
                button.label = "Resume"
            else:
                button.label = "Pause"
