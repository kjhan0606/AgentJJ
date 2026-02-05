"""File browser modal for selecting files to provide context to Gemini."""

from pathlib import Path
from typing import List, Optional

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, DirectoryTree, Label, Static, Tree
from textual.widgets.tree import TreeNode


class FileBrowserModal(ModalScreen[dict | None]):
    """Modal for browsing and selecting files."""

    DEFAULT_CSS = """
    FileBrowserModal {
        align: center middle;
    }

    FileBrowserModal > Vertical {
        width: 90;
        height: 35;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    FileBrowserModal > Vertical > Static#browser-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    FileBrowserModal > Vertical > Static#browser-hint {
        color: $text-muted;
        margin-bottom: 1;
    }

    FileBrowserModal > Vertical > Horizontal#browser-content {
        height: 1fr;
    }

    FileBrowserModal > Vertical > Horizontal#browser-content > DirectoryTree {
        width: 1fr;
        height: 100%;
        border: solid $primary-darken-2;
    }

    FileBrowserModal > Vertical > Horizontal#browser-content > Vertical#selected-files {
        width: 30;
        height: 100%;
        border: solid $secondary;
        margin-left: 1;
        padding: 0 1;
    }

    FileBrowserModal > Vertical > Horizontal#browser-content > Vertical#selected-files > Static {
        text-style: bold;
        margin-bottom: 1;
    }

    FileBrowserModal > Vertical > Horizontal#browser-content > Vertical#selected-files > VerticalScroll {
        height: 1fr;
    }

    FileBrowserModal > Vertical > Horizontal.button-row {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    FileBrowserModal Button {
        margin: 0 1;
    }

    .selected-file {
        padding: 0 1;
        margin-bottom: 0;
    }

    .selected-file:hover {
        background: $error-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "취소"),
        ("enter", "select_file", "파일 선택"),
        ("d", "send_tree", "디렉토리 구조 전송"),
    ]

    def __init__(self, working_directory: str):
        """Initialize the modal."""
        super().__init__()
        self.working_directory = working_directory
        self.selected_files: List[str] = []

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("파일 탐색기", id="browser-title")
            yield Static(
                "Enter: 파일 선택 | D: 디렉토리 구조 전송 | Esc: 닫기",
                id="browser-hint"
            )

            with Horizontal(id="browser-content"):
                yield DirectoryTree(self.working_directory, id="file-tree")
                with Vertical(id="selected-files"):
                    yield Static("선택된 파일:")
                    yield VerticalScroll(id="selected-list")

            with Horizontal(classes="button-row"):
                yield Button("디렉토리 구조 전송 (D)", id="send-tree", variant="primary")
                yield Button("선택 파일 전송", id="send-files", variant="success")
                yield Button("닫기", id="close", variant="default")

    def on_mount(self) -> None:
        """Set up after mounting."""
        tree = self.query_one("#file-tree", DirectoryTree)
        tree.focus()

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        """Handle file selection in the tree."""
        file_path = str(event.path.relative_to(self.working_directory))
        if file_path not in self.selected_files:
            self.selected_files.append(file_path)
            self._update_selected_list()

    def _update_selected_list(self) -> None:
        """Update the selected files list display."""
        selected_list = self.query_one("#selected-list", VerticalScroll)
        selected_list.remove_children()

        for file_path in self.selected_files:
            label = Label(f"📄 {file_path}", classes="selected-file")
            label.tooltip = "클릭하여 제거"
            selected_list.mount(label)

    def on_label_click(self, event) -> None:
        """Handle clicking on selected file to remove it."""
        if "selected-file" in event.label.classes:
            file_text = str(event.label.renderable)
            # Extract file path (remove emoji)
            file_path = file_text.replace("📄 ", "")
            if file_path in self.selected_files:
                self.selected_files.remove(file_path)
                self._update_selected_list()

    def action_select_file(self) -> None:
        """Select the currently highlighted file."""
        tree = self.query_one("#file-tree", DirectoryTree)
        if tree.cursor_node and tree.cursor_node.data:
            path = tree.cursor_node.data.path
            if path.is_file():
                file_path = str(path.relative_to(self.working_directory))
                if file_path not in self.selected_files:
                    self.selected_files.append(file_path)
                    self._update_selected_list()

    def action_send_tree(self) -> None:
        """Send directory structure to Gemini."""
        self.dismiss({"action": "tree"})

    def action_cancel(self) -> None:
        """Cancel and close."""
        self.dismiss(None)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "send-tree":
            self.dismiss({"action": "tree"})
        elif event.button.id == "send-files":
            if self.selected_files:
                self.dismiss({"action": "files", "files": self.selected_files.copy()})
            else:
                self.dismiss(None)
        elif event.button.id == "close":
            self.dismiss(None)
