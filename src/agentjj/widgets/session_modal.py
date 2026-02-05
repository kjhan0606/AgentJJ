"""Session management modal."""

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, ListItem, ListView, Static

from ..models.messages import Session
from typing import List, Optional


class SessionItem(ListItem):
    """A session item in the list."""

    def __init__(self, session: Session):
        """Initialize the session item."""
        super().__init__()
        self.session = session

    def compose(self) -> ComposeResult:
        """Compose the session item."""
        updated = self.session.updated_at.strftime("%m/%d %H:%M")
        msg_count = len(self.session.messages)
        yield Static(f"{self.session.name} ({msg_count} msgs) - {updated}")


class SessionModal(ModalScreen[dict | None]):
    """Modal for session management."""

    DEFAULT_CSS = """
    SessionModal {
        align: center middle;
    }

    SessionModal > Vertical {
        width: 80;
        height: 30;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    SessionModal > Vertical > Static#session-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    SessionModal > Vertical > ListView {
        height: 1fr;
        border: solid $primary-darken-2;
        margin-bottom: 1;
    }

    SessionModal > Vertical > Horizontal.input-row {
        height: 3;
        margin-bottom: 1;
    }

    SessionModal > Vertical > Horizontal.input-row > Input {
        width: 1fr;
    }

    SessionModal > Vertical > Horizontal.input-row > Button {
        width: auto;
        margin-left: 1;
    }

    SessionModal > Vertical > Horizontal.button-row {
        height: auto;
        align: center middle;
    }

    SessionModal Button {
        margin: 0 1;
    }

    SessionModal ListItem {
        padding: 0 1;
    }

    SessionModal ListItem:hover {
        background: $primary-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "취소"),
    ]

    def __init__(self, sessions: List[Session], current_session_id: Optional[str] = None):
        """Initialize the modal."""
        super().__init__()
        self.sessions = sessions
        self.current_session_id = current_session_id

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        with Vertical():
            yield Static("세션 관리", id="session-title")

            yield ListView(
                *[SessionItem(s) for s in self.sessions],
                id="session-list",
            )

            with Horizontal(classes="input-row"):
                yield Input(placeholder="새 세션 이름...", id="new-session-name")
                yield Button("새 세션", id="new-session", variant="primary")

            with Horizontal(classes="button-row"):
                yield Button("열기", id="open", variant="success")
                yield Button("삭제", id="delete", variant="error")
                yield Button("닫기", id="close", variant="default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "new-session":
            name_input = self.query_one("#new-session-name", Input)
            name = name_input.value.strip() or None
            self.dismiss({"action": "new", "name": name})

        elif event.button.id == "open":
            list_view = self.query_one("#session-list", ListView)
            if list_view.highlighted_child is not None:
                item = list_view.highlighted_child
                if isinstance(item, SessionItem):
                    self.dismiss({"action": "open", "session_id": item.session.id})

        elif event.button.id == "delete":
            list_view = self.query_one("#session-list", ListView)
            if list_view.highlighted_child is not None:
                item = list_view.highlighted_child
                if isinstance(item, SessionItem):
                    self.dismiss({"action": "delete", "session_id": item.session.id})

        elif event.button.id == "close":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click on session."""
        if isinstance(event.item, SessionItem):
            self.dismiss({"action": "open", "session_id": event.item.session.id})

    def action_cancel(self) -> None:
        """Cancel and close."""
        self.dismiss(None)
