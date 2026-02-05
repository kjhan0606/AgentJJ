"""History search modal."""

from datetime import datetime
from pathlib import Path
from typing import List, Tuple

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Static, ListView, ListItem

from ..services.session_service import SessionService
from ..models.messages import Message, MessageRole


class HistoryItem(ListItem):
    """A history item in the list."""

    def __init__(self, message: Message, session_id: str, session_name: str):
        """Initialize the history item."""
        super().__init__()
        self.message = message
        self.session_id = session_id
        self.session_name = session_name

    def compose(self) -> ComposeResult:
        """Compose the history item."""
        role_icon = {
            MessageRole.USER: "👤",
            MessageRole.ASSISTANT: "🤖",
            MessageRole.SYSTEM: "⚙️",
            MessageRole.CLAUDE_RESULT: "📋",
        }.get(self.message.role, "💬")

        content = self.message.content[:60] + "..." if len(self.message.content) > 60 else self.message.content
        content = content.replace("\n", " ")
        timestamp = self.message.timestamp[:10] if self.message.timestamp else ""

        yield Static(
            f"{role_icon} {content}\n"
            f"   [dim]{self.session_name} • {timestamp}[/dim]"
        )


class HistorySearchModal(ModalScreen[Tuple[str, str] | None]):
    """Modal for searching conversation history."""

    DEFAULT_CSS = """
    HistorySearchModal {
        align: center middle;
    }

    HistorySearchModal > Vertical {
        width: 90;
        height: 40;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    HistorySearchModal > Vertical > Static#history-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    HistorySearchModal > Vertical > Input#search {
        margin-bottom: 1;
    }

    HistorySearchModal > Vertical > Static#results-count {
        height: 1;
        margin-bottom: 1;
    }

    HistorySearchModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    HistorySearchModal > Vertical > Horizontal#content > ListView {
        width: 1fr;
        border: solid $primary-darken-2;
    }

    HistorySearchModal > Vertical > Horizontal#content > VerticalScroll#preview {
        width: 1fr;
        margin-left: 1;
        border: solid $secondary;
        padding: 1;
    }

    HistorySearchModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    HistorySearchModal Button {
        margin: 0 1;
    }

    HistorySearchModal ListItem {
        padding: 0 1;
    }

    HistorySearchModal ListItem:hover {
        background: $primary-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "use", "Use"),
    ]

    def __init__(self, session_service: SessionService):
        """Initialize the modal."""
        super().__init__()
        self.session_service = session_service
        self.search_results: List[Tuple[Message, str, str]] = []
        self.selected_result: Tuple[Message, str, str] | None = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("🔍 Search History", id="history-title")
            yield Input(placeholder="Search conversations...", id="search")
            yield Static("Enter a search term", id="results-count")

            with Horizontal(id="content"):
                yield ListView(id="history-list")
                with VerticalScroll(id="preview"):
                    yield Static("Select a result to preview", id="preview-content")

            with Horizontal(id="buttons"):
                yield Button("Use Content", id="use", variant="success")
                yield Button("Cancel", id="cancel", variant="default")

    def on_input_changed(self, event: Input.Changed) -> None:
        """Search history based on query."""
        query = event.value.strip()
        if len(query) < 2:
            self.search_results = []
            self._update_results()
            return

        self.search_results = self._search_all_sessions(query)
        self._update_results()

    def _search_all_sessions(self, query: str) -> List[Tuple[Message, str, str]]:
        """Search all sessions for matching messages."""
        results = []
        query_lower = query.lower()

        for session_info in self.session_service.list_sessions():
            session = self.session_service.load_session(session_info["id"])
            if not session:
                continue

            for message in session.messages:
                if query_lower in message.content.lower():
                    results.append((message, session.id, session.name))

        # Sort by timestamp, newest first
        results.sort(key=lambda x: x[0].timestamp or "", reverse=True)
        return results[:100]  # Limit to 100 results

    def _update_results(self) -> None:
        """Update the results list."""
        list_view = self.query_one("#history-list", ListView)
        list_view.clear()

        count = len(self.search_results)
        count_label = self.query_one("#results-count", Static)

        if count == 0:
            count_label.update("No results found")
        else:
            count_label.update(f"Found {count} result{'s' if count != 1 else ''}")

        for message, session_id, session_name in self.search_results:
            list_view.append(HistoryItem(message, session_id, session_name))

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Update preview when result is highlighted."""
        if isinstance(event.item, HistoryItem):
            self.selected_result = (
                event.item.message,
                event.item.session_id,
                event.item.session_name,
            )
            preview = self.query_one("#preview-content", Static)
            msg = event.item.message

            role_name = {
                MessageRole.USER: "User",
                MessageRole.ASSISTANT: "Gemini",
                MessageRole.SYSTEM: "System",
                MessageRole.CLAUDE_RESULT: "Claude Result",
            }.get(msg.role, "Unknown")

            preview.update(
                f"Session: {event.item.session_name}\n"
                f"Role: {role_name}\n"
                f"Time: {msg.timestamp or 'Unknown'}\n\n"
                f"Content:\n{msg.content}"
            )

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    def action_use(self) -> None:
        """Use the selected content."""
        if self.selected_result:
            message, session_id, _ = self.selected_result
            self.dismiss((message.content, session_id))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "use":
            self.action_use()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, HistoryItem):
            self.selected_result = (
                event.item.message,
                event.item.session_id,
                event.item.session_name,
            )
            self.action_use()
