"""SSH connection modal widget."""

from typing import Optional

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal
from textual.screen import ModalScreen
from textual.widgets import Button, Static, Input, Select, ListView, ListItem

from ..ssh_remote import SSHConfig, SSHManager, get_ssh_manager


class SSHConfigItem(ListItem):
    """An SSH config item in the list."""

    def __init__(self, name: str, config: SSHConfig):
        """Initialize the item."""
        super().__init__()
        self.config_name = name
        self.config = config

    def compose(self) -> ComposeResult:
        """Compose the item."""
        yield Static(
            f"🔗 {self.config_name}\n"
            f"   [dim]{self.config.username}@{self.config.host}:{self.config.port}[/dim]"
        )


class SSHModal(ModalScreen[Optional[str]]):
    """Modal for managing SSH connections."""

    DEFAULT_CSS = """
    SSHModal {
        align: center middle;
    }

    SSHModal > Vertical {
        width: 70;
        height: 35;
        background: $surface;
        border: thick $primary;
        padding: 1 2;
    }

    SSHModal > Vertical > Static#ssh-title {
        text-align: center;
        text-style: bold;
        background: $primary;
        padding: 1;
        margin-bottom: 1;
    }

    SSHModal > Vertical > Horizontal#content {
        height: 1fr;
    }

    SSHModal > Vertical > Horizontal#content > Vertical#list-panel {
        width: 1fr;
        border: solid $primary-darken-2;
    }

    SSHModal > Vertical > Horizontal#content > Vertical#form-panel {
        width: 1fr;
        margin-left: 1;
        padding: 1;
    }

    SSHModal Input {
        margin-bottom: 1;
    }

    SSHModal > Vertical > Horizontal#buttons {
        height: auto;
        align: center middle;
        margin-top: 1;
    }

    SSHModal Button {
        margin: 0 1;
    }

    SSHModal ListItem {
        padding: 0 1;
    }

    SSHModal ListItem:hover {
        background: $primary-darken-2;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Cancel"),
        ("enter", "connect", "Connect"),
    ]

    def __init__(self):
        """Initialize the modal."""
        super().__init__()
        self.ssh_manager = get_ssh_manager()
        self.selected_name: Optional[str] = None

    def compose(self) -> ComposeResult:
        """Compose the modal."""
        configs = self.ssh_manager.list_configs()

        with Vertical():
            yield Static("🔐 SSH Connections", id="ssh-title")

            with Horizontal(id="content"):
                with Vertical(id="list-panel"):
                    yield Static("[bold]Saved Connections[/bold]")
                    items = []
                    for name in configs:
                        config = self.ssh_manager.get_config(name)
                        if config:
                            items.append(SSHConfigItem(name, config))
                    yield ListView(*items, id="ssh-list")

                with Vertical(id="form-panel"):
                    yield Static("[bold]New Connection[/bold]")
                    yield Input(placeholder="Connection Name", id="conn-name")
                    yield Input(placeholder="Host", id="host")
                    yield Input(placeholder="Port (default: 22)", id="port")
                    yield Input(placeholder="Username", id="username")
                    yield Input(placeholder="Key File (optional)", id="keyfile")

            with Horizontal(id="buttons"):
                yield Button("Connect", id="connect", variant="success")
                yield Button("Add New", id="add", variant="primary")
                yield Button("Delete", id="delete", variant="error")
                yield Button("Cancel", id="cancel", variant="default")

    def on_list_view_highlighted(self, event: ListView.Highlighted) -> None:
        """Update selection when item is highlighted."""
        if isinstance(event.item, SSHConfigItem):
            self.selected_name = event.item.config_name
            # Fill form with selected config
            config = event.item.config
            self.query_one("#conn-name", Input).value = event.item.config_name
            self.query_one("#host", Input).value = config.host
            self.query_one("#port", Input).value = str(config.port) if config.port != 22 else ""
            self.query_one("#username", Input).value = config.username
            self.query_one("#keyfile", Input).value = config.key_file or ""

    def action_cancel(self) -> None:
        """Cancel selection."""
        self.dismiss(None)

    async def action_connect(self) -> None:
        """Connect to selected or new host."""
        if self.selected_name:
            # Try to connect
            session = await self.ssh_manager.connect(self.selected_name)
            if session and session.connected:
                self.notify(f"Connected to {self.selected_name}")
                self.dismiss(self.selected_name)
            else:
                self.notify("Connection failed", severity="error")
        else:
            # Try to connect with form data
            await self._connect_from_form()

    async def _connect_from_form(self) -> None:
        """Create connection from form data."""
        name = self.query_one("#conn-name", Input).value.strip()
        host = self.query_one("#host", Input).value.strip()
        port_str = self.query_one("#port", Input).value.strip()
        username = self.query_one("#username", Input).value.strip()
        keyfile = self.query_one("#keyfile", Input).value.strip()

        if not host:
            self.notify("Host is required", severity="error")
            return

        port = int(port_str) if port_str.isdigit() else 22

        config = SSHConfig(
            host=host,
            port=port,
            username=username,
            key_file=keyfile if keyfile else None,
        )

        session = await self.ssh_manager.connect_new(config)
        if session.connected:
            # Save config if name provided
            if name:
                self.ssh_manager.add_config(name, config)
                self._refresh_list()
            self.notify(f"Connected to {host}")
            self.dismiss(name or host)
        else:
            self.notify("Connection failed", severity="error")

    def _add_new_config(self) -> None:
        """Add new config from form."""
        name = self.query_one("#conn-name", Input).value.strip()
        host = self.query_one("#host", Input).value.strip()
        port_str = self.query_one("#port", Input).value.strip()
        username = self.query_one("#username", Input).value.strip()
        keyfile = self.query_one("#keyfile", Input).value.strip()

        if not name or not host:
            self.notify("Name and Host are required", severity="error")
            return

        port = int(port_str) if port_str.isdigit() else 22

        config = SSHConfig(
            host=host,
            port=port,
            username=username,
            key_file=keyfile if keyfile else None,
        )

        self.ssh_manager.add_config(name, config)
        self._refresh_list()
        self.notify(f"Added connection: {name}")

        # Clear form
        self.query_one("#conn-name", Input).value = ""
        self.query_one("#host", Input).value = ""
        self.query_one("#port", Input).value = ""
        self.query_one("#username", Input).value = ""
        self.query_one("#keyfile", Input).value = ""

    def _delete_selected(self) -> None:
        """Delete the selected config."""
        if self.selected_name:
            self.ssh_manager.remove_config(self.selected_name)
            self._refresh_list()
            self.notify(f"Deleted: {self.selected_name}")
            self.selected_name = None

    def _refresh_list(self) -> None:
        """Refresh the config list."""
        list_view = self.query_one("#ssh-list", ListView)
        list_view.clear()
        for name in self.ssh_manager.list_configs():
            config = self.ssh_manager.get_config(name)
            if config:
                list_view.append(SSHConfigItem(name, config))

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Handle button presses."""
        if event.button.id == "connect":
            self.run_worker(self.action_connect())
        elif event.button.id == "add":
            self._add_new_config()
        elif event.button.id == "delete":
            self._delete_selected()
        elif event.button.id == "cancel":
            self.dismiss(None)

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handle double-click selection."""
        if isinstance(event.item, SSHConfigItem):
            self.selected_name = event.item.config_name
            self.run_worker(self.action_connect())
