"""Provider selection modal for choosing AI planning provider."""

from typing import Optional, List, Dict, Any

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Select, Label

from ..services.providers import ProviderType, get_available_providers


class ProviderSelectModal(ModalScreen[Optional[Dict[str, Any]]]):
    """Modal for selecting AI planning provider."""

    DEFAULT_CSS = """
    ProviderSelectModal {
        align: center middle;
    }

    ProviderSelectModal > Vertical {
        width: 70;
        height: auto;
        max-height: 30;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ProviderSelectModal > Vertical > Static#title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ProviderSelectModal Label {
        margin-top: 1;
        margin-bottom: 0;
    }

    ProviderSelectModal Select {
        width: 100%;
        margin-bottom: 1;
    }

    ProviderSelectModal .status {
        margin: 1 0;
        padding: 1;
        background: $surface-darken-1;
    }

    ProviderSelectModal .status-available {
        color: $success;
    }

    ProviderSelectModal .status-unavailable {
        color: $error;
    }

    ProviderSelectModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ProviderSelectModal Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
    ]

    def __init__(self, current_provider: ProviderType, current_model: str = ""):
        """Initialize the modal."""
        super().__init__()
        self.current_provider = current_provider
        self.current_model = current_model
        self._providers = get_available_providers()
        self._selected_provider: Optional[ProviderType] = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("🔄 AI Provider 선택", id="title")

            yield Label("Planning Provider")
            provider_options = [
                (f"{p['name']} {'✓' if p['available'] else '(API 키 필요)'}", p["type"].value)
                for p in self._providers
            ]
            yield Select(
                provider_options,
                value=self.current_provider.value,
                id="provider-select"
            )

            yield Static("", id="provider-status", classes="status")

            yield Label("Model")
            yield Select([], id="model-select", disabled=True)

            with Horizontal(id="buttons"):
                yield Button("적용", id="apply", variant="success")
                yield Button("취소", id="cancel", variant="default")

    def on_mount(self) -> None:
        """Update UI on mount."""
        self._update_provider_info(self.current_provider.value)

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handle select changes."""
        if event.select.id == "provider-select":
            self._update_provider_info(event.value)

    def _update_provider_info(self, provider_value: str) -> None:
        """Update provider info display."""
        provider_info = next(
            (p for p in self._providers if p["type"].value == provider_value),
            None
        )
        if not provider_info:
            return

        self._selected_provider = provider_info["type"]

        # Update status
        status_widget = self.query_one("#provider-status", Static)
        if provider_info["available"]:
            status_widget.update(f"✅ 사용 가능 - 기본 모델: {provider_info['default_model']}")
            status_widget.remove_class("status-unavailable")
            status_widget.add_class("status-available")
        else:
            env_vars = {
                "gemini": "GEMINI_API_KEY",
                "openai": "OPENAI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY",
            }
            env_var = env_vars.get(provider_value, "")
            status_widget.update(f"❌ API 키 필요: {env_var}")
            status_widget.remove_class("status-available")
            status_widget.add_class("status-unavailable")

        # Update model select
        model_select = self.query_one("#model-select", Select)
        models = provider_info["models"]
        model_options = [(m, m) for m in models]

        # Determine current model value
        current_model = self.current_model if self._selected_provider == self.current_provider else provider_info["default_model"]
        if current_model not in models:
            current_model = provider_info["default_model"]

        model_select.set_options(model_options)
        model_select.value = current_model
        model_select.disabled = not provider_info["available"]

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "apply":
            if self._selected_provider:
                provider_info = next(
                    (p for p in self._providers if p["type"] == self._selected_provider),
                    None
                )
                if provider_info and provider_info["available"]:
                    model_select = self.query_one("#model-select", Select)
                    self.dismiss({
                        "provider": self._selected_provider,
                        "model": model_select.value,
                    })
                else:
                    self.notify("선택한 Provider를 사용할 수 없습니다.", severity="error")
        elif event.button.id == "cancel":
            self.dismiss(None)
