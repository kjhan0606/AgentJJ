"""SSH remote execution support."""

import asyncio
import os
from dataclasses import dataclass, field
from typing import Optional, Callable, AsyncIterator
from pathlib import Path


@dataclass
class SSHConfig:
    """SSH connection configuration."""

    host: str
    port: int = 22
    username: str = ""
    key_file: Optional[str] = None
    password: Optional[str] = None
    timeout: int = 30

    @classmethod
    def from_dict(cls, data: dict) -> "SSHConfig":
        """Create from dictionary."""
        return cls(
            host=data.get("host", ""),
            port=data.get("port", 22),
            username=data.get("username", ""),
            key_file=data.get("key_file"),
            password=data.get("password"),
            timeout=data.get("timeout", 30),
        )

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "host": self.host,
            "port": self.port,
            "username": self.username,
            "key_file": self.key_file,
            "timeout": self.timeout,
        }

    def get_ssh_command_args(self) -> list[str]:
        """Get SSH command arguments."""
        args = ["ssh"]

        if self.port != 22:
            args.extend(["-p", str(self.port)])

        if self.key_file:
            args.extend(["-i", self.key_file])

        args.extend(["-o", "StrictHostKeyChecking=no"])
        args.extend(["-o", f"ConnectTimeout={self.timeout}"])

        if self.username:
            args.append(f"{self.username}@{self.host}")
        else:
            args.append(self.host)

        return args


@dataclass
class SSHSession:
    """An active SSH session."""

    config: SSHConfig
    process: Optional[asyncio.subprocess.Process] = None
    connected: bool = False

    async def connect(self) -> bool:
        """Test SSH connection."""
        try:
            args = self.config.get_ssh_command_args()
            args.append("echo 'connected'")

            proc = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=self.config.timeout
            )

            self.connected = proc.returncode == 0
            return self.connected

        except asyncio.TimeoutError:
            self.connected = False
            return False
        except Exception:
            self.connected = False
            return False

    async def execute(
        self,
        command: str,
        on_output: Optional[Callable[[str], None]] = None
    ) -> tuple[int, str, str]:
        """Execute a command remotely."""
        args = self.config.get_ssh_command_args()
        args.append(command)

        try:
            self.process = await asyncio.create_subprocess_exec(
                *args,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )

            stdout_data = []
            stderr_data = []

            async def read_stream(stream, data_list, is_stdout=True):
                while True:
                    line = await stream.readline()
                    if not line:
                        break
                    decoded = line.decode("utf-8", errors="replace")
                    data_list.append(decoded)
                    if on_output:
                        on_output(decoded)

            await asyncio.gather(
                read_stream(self.process.stdout, stdout_data, True),
                read_stream(self.process.stderr, stderr_data, False),
            )

            await self.process.wait()

            return (
                self.process.returncode or 0,
                "".join(stdout_data),
                "".join(stderr_data)
            )

        except Exception as e:
            return (-1, "", str(e))

    async def execute_stream(
        self,
        command: str
    ) -> AsyncIterator[str]:
        """Execute command with streaming output."""
        args = self.config.get_ssh_command_args()
        args.append(command)

        self.process = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )

        while True:
            line = await self.process.stdout.readline()
            if not line:
                break
            yield line.decode("utf-8", errors="replace")

        await self.process.wait()

    def cancel(self) -> None:
        """Cancel the current execution."""
        if self.process:
            self.process.terminate()

    async def close(self) -> None:
        """Close the session."""
        self.cancel()
        self.connected = False


class SSHManager:
    """Manager for SSH connections."""

    def __init__(self, config_dir: Optional[str] = None):
        """Initialize the manager."""
        self.config_dir = config_dir or os.path.expanduser("~/.config/agentjj")
        self.sessions: dict[str, SSHSession] = {}
        self.saved_configs: dict[str, SSHConfig] = {}
        self._load_configs()

    def _load_configs(self) -> None:
        """Load saved SSH configs."""
        import json
        config_file = Path(self.config_dir) / "ssh_configs.json"

        if config_file.exists():
            try:
                with open(config_file) as f:
                    data = json.load(f)
                for name, config_data in data.items():
                    self.saved_configs[name] = SSHConfig.from_dict(config_data)
            except Exception:
                pass

    def _save_configs(self) -> None:
        """Save SSH configs."""
        import json
        config_file = Path(self.config_dir) / "ssh_configs.json"
        config_file.parent.mkdir(parents=True, exist_ok=True)

        data = {
            name: config.to_dict()
            for name, config in self.saved_configs.items()
        }

        with open(config_file, "w") as f:
            json.dump(data, f, indent=2)

    def add_config(self, name: str, config: SSHConfig) -> None:
        """Add or update a saved config."""
        self.saved_configs[name] = config
        self._save_configs()

    def remove_config(self, name: str) -> None:
        """Remove a saved config."""
        if name in self.saved_configs:
            del self.saved_configs[name]
            self._save_configs()

    def get_config(self, name: str) -> Optional[SSHConfig]:
        """Get a saved config."""
        return self.saved_configs.get(name)

    def list_configs(self) -> list[str]:
        """List all saved config names."""
        return list(self.saved_configs.keys())

    async def connect(self, name: str) -> Optional[SSHSession]:
        """Connect to a saved host."""
        config = self.saved_configs.get(name)
        if not config:
            return None

        session = SSHSession(config=config)
        if await session.connect():
            self.sessions[name] = session
            return session
        return None

    async def connect_new(self, config: SSHConfig) -> SSHSession:
        """Connect to a new host."""
        session = SSHSession(config=config)
        await session.connect()
        return session

    def get_session(self, name: str) -> Optional[SSHSession]:
        """Get an active session."""
        return self.sessions.get(name)

    async def disconnect(self, name: str) -> None:
        """Disconnect a session."""
        session = self.sessions.get(name)
        if session:
            await session.close()
            del self.sessions[name]

    async def disconnect_all(self) -> None:
        """Disconnect all sessions."""
        for session in self.sessions.values():
            await session.close()
        self.sessions.clear()


# Global manager instance
_ssh_manager: Optional[SSHManager] = None


def get_ssh_manager() -> SSHManager:
    """Get the global SSH manager."""
    global _ssh_manager
    if _ssh_manager is None:
        _ssh_manager = SSHManager()
    return _ssh_manager
