"""Image management modal widget."""

from pathlib import Path
from typing import List, Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, Grid
from textual.screen import ModalScreen
from textual.widgets import Button, Static, ListView, ListItem, DirectoryTree

from ..image_support import ImageManager, ImageData, SUPPORTED_FORMATS


class ImageItem(ListItem):
    """An image item in the list."""

    def __init__(self, image: ImageData, index: int):
        """Initialize the image item."""
        super().__init__()
        self.image = image
        self.index = index

    def compose(self) -> ComposeResult:
        """Compose the image item."""
        name = Path(self.image.file_path).name if self.image.file_path else f"Image {self.index + 1}"
        size_kb = self.image.size_bytes / 1024
        dim = f"{self.image.width}x{self.image.height}" if self.image.width else "?"

        yield Static(f"🖼️ {name} ({dim}, {size_kb:.1f}KB)")


class ImageModal(ModalScreen[List[ImageData] | None]):
    """Modal for managing images to send to Gemini."""

    DEFAULT_CSS = """
    ImageModal {
        align: center middle;
    }

    ImageModal > Vertical {
        width: 80;
        height: 40;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    ImageModal > Vertical > Static#image-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    ImageModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    ImageModal > Vertical > Horizontal#content > Vertical#file-browser {
        width: 1fr;
        border: solid $secondary;
    }

    ImageModal > Vertical > Horizontal#content > Vertical#image-list {
        width: 1fr;
        margin-left: 1;
    }

    ImageModal > Vertical > Horizontal#content > Vertical#image-list > ListView {
        height: 1fr;
        border: solid $primary-darken-2;
    }

    ImageModal > Vertical > Static#image-info {
        height: 2;
        margin-top: 1;
    }

    ImageModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    ImageModal Button {
        margin: 0 1;
    }

    ImageModal ListItem {
        padding: 0 1;
    }

    ImageModal ListItem:hover {
        background: $primary-darken-2;
    }

    ImageModal DirectoryTree {
        height: 1fr;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "confirm", "Confirm"),
        ("delete", "remove", "Remove"),
    ]

    def __init__(self, working_directory: str = "."):
        """Initialize the modal."""
        super().__init__()
        self.working_directory = working_directory
        self.image_manager = ImageManager()

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        formats = ", ".join(f.lstrip(".") for f in SUPPORTED_FORMATS.keys())

        with Vertical():
            yield Static(f"🖼️ Add Images (Supported: {formats})", id="image-title")

            with Horizontal(id="content"):
                with Vertical(id="file-browser"):
                    yield Static("[bold]Select Images[/bold]")
                    yield DirectoryTree(self.working_directory, id="dir-tree")

                with Vertical(id="image-list"):
                    yield Static("[bold]Added Images[/bold]")
                    yield ListView(id="images")

            yield Static("Select image files from the left panel", id="image-info")

            with Horizontal(id="buttons"):
                yield Button("Send to Gemini", id="confirm", variant="success")
                yield Button("Remove Selected", id="remove", variant="warning")
                yield Button("Clear All", id="clear", variant="error")
                yield Button("Cancel", id="cancel", variant="default")

    def on_directory_tree_file_selected(self, event: DirectoryTree.FileSelected) -> None:
        """Handle file selection from directory tree."""
        file_path = str(event.path)

        if self.image_manager.processor.is_supported(file_path):
            image = self.image_manager.add_image(file_path)
            if image:
                self._refresh_list()
                self._update_info()
            else:
                self._update_info("Failed to load image or max images reached")
        else:
            self._update_info("Unsupported image format")

    def _refresh_list(self) -> None:
        """Refresh the image list."""
        list_view = self.query_one("#images", ListView)
        list_view.clear()
        for i, image in enumerate(self.image_manager.images):
            list_view.append(ImageItem(image, i))

    def _update_info(self, message: str = "") -> None:
        """Update the info display."""
        info = self.query_one("#image-info", Static)
        if message:
            info.update(message)
        else:
            count = len(self.image_manager.images)
            total_size = self.image_manager.get_total_size() / 1024
            info.update(f"{count} image(s) selected ({total_size:.1f}KB total)")

    def action_cancel(self) -> None:
        """Cancel and close."""
        self.dismiss(None)

    def action_confirm(self) -> None:
        """Confirm and return images."""
        if self.image_manager.images:
            self.dismiss(self.image_manager.images.copy())
        else:
            self.dismiss(None)

    def action_remove(self) -> None:
        """Remove selected image."""
        list_view = self.query_one("#images", ListView)
        if list_view.highlighted_child and isinstance(list_view.highlighted_child, ImageItem):
            index = list_view.highlighted_child.index
            self.image_manager.remove_image(index)
            self._refresh_list()
            self._update_info()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "confirm":
            self.action_confirm()
        elif event.button.id == "cancel":
            self.dismiss(None)
        elif event.button.id == "remove":
            self.action_remove()
        elif event.button.id == "clear":
            self.image_manager.clear()
            self._refresh_list()
            self._update_info()
