"""Bookmark management modal."""

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static, ListView, ListItem, TextArea

from ..bookmarks import BookmarkManager, Bookmark


class BookmarkItem(ListItem):
    """A bookmark item in the list."""

    def __init__(self, bookmark: Bookmark):
        """Initialize the bookmark item."""
        super().__init__()
        self.bookmark = bookmark

    def compose(self) -> ComposeResult:
        """Compose the bookmark item."""
        tags = " ".join(f"[dim]#{t}[/dim]" for t in self.bookmark.tags[:3])
        preview = self.bookmark.content[:40] + "..." if len(self.bookmark.content) > 40 else self.bookmark.content
        yield Static(
            f"🔖 {self.bookmark.title}\n"
            f"   [dim]{preview}[/dim] {tags}"
        )


class BookmarkModal(ModalScreen[str | None]):
    """Modal for managing bookmarks."""

    DEFAULT_CSS = """
    BookmarkModal {
        align: center middle;
    }

    BookmarkModal > Vertical {
        width: 80;
        height: 35;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    BookmarkModal > Vertical > Static#bookmark-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    BookmarkModal > Vertical > Input#search {
        margin-bottom: 1;
    }

    BookmarkModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    BookmarkModal > Vertical > Horizontal#content > ListView {
        width: 1fr;
        border: solid $primary-darken-2;
    }

    BookmarkModal > Vertical > Horizontal#content > Vertical#preview {
        width: 1fr;
        margin-left: 1;
        border: solid $secondary;
        padding: 1;
    }

    BookmarkModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    BookmarkModal Button {
        margin: 0 1;
    }

    BookmarkModal ListItem {
        padding: 0 1;
    }

    BookmarkModal ListItem:hover {
        background: $primary-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "use", "Use"),
        ("delete", "delete_bookmark", "Delete"),
    ]

    def __init__(self, bookmark_manager: BookmarkManager):
        """Initialize the modal."""
        super().__init__()
        self.bookmark_manager = bookmark_manager
        self.bookmarks = bookmark_manager.get_all()
        self.selected_bookmark: Bookmark | None = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("🔖 Bookmarks", id="bookmark-title")
            yield Input(placeholder="Search bookmarks or #tags...", id="search")

            with Horizontal(id="content"):
                yield ListView(
                    *[BookmarkItem(b) for b in self.bookmarks],
                    id="bookmark-list"
                )
                with Vertical(id="preview"):
                    yield Static("Select a bookmark", id="preview-content")

            with Horizontal(id="buttons"):
                yield Button("Use", id="use", variant="success")
                yield Button("Delete", id="delete", variant="error")
                yield Button("Cancel", id="cancel", variant="default")

    def on_input_changed(self, event: Input.Changed) -> None:
        """Filter bookmarks based on search."""
        query = event.value
        if query:
            if query.startswith("#"):
                tag = query[1:]
                filtered = self.bookmark_manager.get_by_tag(tag)
            else:
                filtered = self.bookmark_manager.search(query)
        else:
            filtered = self.bookmarks

        list_view = self.query_one("#bookmark-list", ListView)
        list_view.clear()
        for bookmark in filtered:
            list_view.append(BookmarkItem(bookmark))

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Update preview when bookmark is highlighted."""
        if isinstance(event.item, BookmarkItem):
            self.selected_bookmark = event.item.bookmark
            preview = self.query_one("#preview-content", Static)
            b = self.selected_bookmark
            tags = " ".join(f"#{t}" for t in b.tags)
            preview.update(
                f"🔖 {b.title}\n\n"
                f"Tags: {tags or 'None'}\n"
                f"Created: {b.created_at[:10]}\n\n"
                f"Content:\n{b.content}\n\n"
                f"Notes:\n{b.notes or 'No notes'}"
            )

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def action_use(self) -> None:
        """Use the selected bookmark."""
        if self.selected_bookmark:
            self.dismiss(self.selected_bookmark.content)

    def action_delete_bookmark(self) -> None:
        """Delete the selected bookmark."""
        if self.selected_bookmark:
            self.bookmark_manager.delete(self.selected_bookmark.id)
            self.bookmarks = self.bookmark_manager.get_all()
            self._refresh_list()
            self.selected_bookmark = None

    def _refresh_list(self) -> None:
        """Refresh the bookmark list."""
        list_view = self.query_one("#bookmark-list", ListView)
        list_view.clear()
        for bookmark in self.bookmarks:
            list_view.append(BookmarkItem(bookmark))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "use":
            self.action_use()
        elif event.button.id == "delete":
            self.action_delete_bookmark()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, BookmarkItem):
            self.selected_bookmark = event.item.bookmark
            self.dismiss(self.selected_bookmark.content)
