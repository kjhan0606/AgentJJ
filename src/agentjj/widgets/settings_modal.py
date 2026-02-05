"""Settings modal for configuration."""

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select, Static

from ..config import Config, FileRequestMode


class SettingsModal(ModalScreen[dict | None]):
    """Modal for application settings."""

    DEFAULT_CSS = """
    SettingsModal {
        align: center middle;
    }

    SettingsModal > Vertical {
        width: 70;
        height: auto;
        max-height: 85%;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    SettingsModal > Vertical > Static#settings-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    SettingsModal > Vertical > Vertical.setting-group {
        height: auto;
        margin-bottom: 1;
    }

    SettingsModal > Vertical > Vertical.setting-group > Label {
        margin-bottom: 0;
    }

    SettingsModal > Vertical > Vertical.setting-group > Static.setting-desc {
        color: $text-muted;
        margin-bottom: 0;
    }

    SettingsModal > Vertical > Vertical.setting-group > Select {
        width: 100%;
    }

    SettingsModal > Vertical > Vertical.setting-group > Input {
        width: 100%;
    }

    SettingsModal > Vertical > Horizontal {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    SettingsModal Button {
        margin: 0 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "취소"),
    ]

    def __init__(
        self,
        current_model: str,
        current_workdir: str,
        current_file_mode: FileRequestMode = FileRequestMode.AUTO,
    ):
        """Initialize the modal."""
        super().__init__()
        self.current_model = current_model
        self.current_workdir = current_workdir
        self.current_file_mode = current_file_mode

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        models = Config.available_models()
        model_options = [(m, m) for m in models]
        file_mode_options = FileRequestMode.choices()

        with Vertical():
            yield Static("⚙️ 설정", id="settings-title")

            with Vertical(classes="setting-group"):
                yield Label("Gemini 모델:")
                yield Select(
                    model_options,
                    value=self.current_model,
                    id="model-select",
                )

            with Vertical(classes="setting-group"):
                yield Label("작업 디렉토리:")
                yield Input(
                    value=self.current_workdir,
                    placeholder="/path/to/working/directory",
                    id="workdir-input",
                )

            with Vertical(classes="setting-group"):
                yield Label("📂 파일 요청 모드:")
                yield Select(
                    file_mode_options,
                    value=self.current_file_mode.value,
                    id="file-mode-select",
                )
                yield Static(
                    self._get_file_mode_description(self.current_file_mode),
                    id="file-mode-desc",
                    classes="setting-desc",
                )

            with Horizontal():
                yield Button("저장", id="save", variant="success")
                yield Button("취소", id="cancel", variant="error")

    def _get_file_mode_description(self, mode: FileRequestMode) -> str:
        """Get description for file mode."""
        descriptions = {
            FileRequestMode.AUTO: "Gemini가 필요한 파일을 자동으로 요청하고 시스템이 자동 로드",
            FileRequestMode.AUTO_CONFIRM: "Gemini가 파일을 요청하면 사용자 확인 후 로드",
            FileRequestMode.PROJECT_SCAN: "대화 시작 시 전체 프로젝트 구조를 먼저 전송",
            FileRequestMode.MANUAL: "수동으로만 파일 전송 (Ctrl+D, Ctrl+F)",
        }
        return descriptions.get(mode, "")

    def on_select_changed(self, event: Select.Changed) -> None:
        """Update description when file mode changes."""
        if event.select.id == "file-mode-select":
            try:
                mode = FileRequestMode(event.value)
                desc = self.query_one("#file-mode-desc", Static)
                desc.update(self._get_file_mode_description(mode))
            except ValueError:
                pass

    def action_cancel(self) -> None:
        """Cancel settings."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "save":
            model_select = self.query_one("#model-select", Select)
            workdir_input = self.query_one("#workdir-input", Input)
            file_mode_select = self.query_one("#file-mode-select", Select)

            self.dismiss({
                "model": str(model_select.value),
                "workdir": workdir_input.value,
                "file_mode": str(file_mode_select.value),
            })
        elif event.button.id == "cancel":
            self.dismiss(None)
