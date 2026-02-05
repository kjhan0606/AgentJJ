"""File request confirmation modal."""

from typing import List

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Checkbox


class FileConfirmModal(ModalScreen[List[str] | None]):
    """Modal to confirm file loading requests from Gemini."""

    DEFAULT_CSS = """
    FileConfirmModal {
        align: center middle;
    }

    FileConfirmModal > Vertical {
        width: 60;
        height: auto;
        max-height: 70%;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    FileConfirmModal > Vertical > Static#confirm-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    FileConfirmModal > Vertical > Static#confirm-desc {
        margin-bottom: 1;
    }

    FileConfirmModal > Vertical > VerticalScroll {
        height: auto;
        max-height: 15;
        border: solid $primary-darken-2;
        padding: 1;
        margin-bottom: 1;
    }

    FileConfirmModal > Vertical > Horizontal {
        height: auto;
        align: center middle;
    }

    FileConfirmModal Button {
        margin: 0 1;
    }

    FileConfirmModal Checkbox {
        margin-bottom: 0;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "취소"),
        ("y", "approve_all", "전체 승인"),
        ("n", "cancel", "거부"),
    ]

    def __init__(self, requested_files: List[str]):
        """Initialize the modal."""
        super().__init__()
        self.requested_files = requested_files

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("📂 파일 로드 요청", id="confirm-title")
            yield Static(
                "Gemini가 다음 파일들을 요청했습니다.\n"
                "로드할 파일을 선택하세요:",
                id="confirm-desc"
            )

            with VerticalScroll():
                for file_path in self.requested_files:
                    yield Checkbox(file_path, value=True, id=f"file-{hash(file_path)}")

            with Horizontal():
                yield Button("선택 로드", id="approve", variant="success")
                yield Button("전체 로드", id="approve-all", variant="primary")
                yield Button("거부", id="cancel", variant="error")

    def action_cancel(self) -> None:
        """Cancel file loading."""
        self.dismiss(None)

    def action_approve_all(self) -> None:
        """Approve all files."""
        self.dismiss(self.requested_files)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "approve":
            # Get selected files
            selected = []
            for file_path in self.requested_files:
                checkbox = self.query_one(f"#file-{hash(file_path)}", Checkbox)
                if checkbox.value:
                    selected.append(file_path)
            self.dismiss(selected if selected else None)

        elif event.button.id == "approve-all":
            self.dismiss(self.requested_files)

        elif event.button.id == "cancel":
            self.dismiss(None)
