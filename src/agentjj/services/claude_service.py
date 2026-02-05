"""Claude-code subprocess service."""

import asyncio
from typing import AsyncIterator, Callable, Optional


class ClaudeService:
    """Service for running claude-code as a subprocess."""

    def __init__(self, claude_command: str = "claude", working_directory: Optional[str] = None,
                 skip_permissions: bool = True):
        """Initialize the Claude service."""
        self.claude_command = claude_command
        self._working_directory = working_directory
        self._skip_permissions = skip_permissions
        self._process: Optional[asyncio.subprocess.Process] = None
        self._cancelled = False

    @property
    def working_directory(self) -> Optional[str]:
        """Get the current working directory."""
        return self._working_directory

    def set_working_directory(self, path: Optional[str]) -> None:
        """Set the working directory for Claude execution."""
        self._working_directory = path

    async def execute(
        self,
        instruction: str,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> str:
        """Execute a Claude-code instruction and return the full output."""
        output_parts = []
        async for chunk in self.execute_stream(instruction):
            output_parts.append(chunk)
            if on_output:
                on_output(chunk)
        return "".join(output_parts)

    async def execute_stream(self, instruction: str) -> AsyncIterator[str]:
        """Execute a Claude-code instruction and stream the output."""
        self._cancelled = False
        cmd = [self.claude_command, "--print"]
        if self._skip_permissions:
            cmd.append("--dangerously-skip-permissions")
        cmd.append(instruction)
        self._process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=self._working_directory,
        )

        if self._process.stdout is None:
            return

        while True:
            if self._cancelled:
                break

            # Read in chunks for real-time streaming
            chunk = await self._process.stdout.read(256)
            if not chunk:
                break

            yield chunk.decode("utf-8", errors="replace")

        await self._process.wait()
        self._process = None

    async def cancel(self) -> None:
        """Cancel the current execution."""
        self._cancelled = True
        if self._process is not None:
            try:
                self._process.terminate()
                await asyncio.wait_for(self._process.wait(), timeout=5.0)
            except asyncio.TimeoutError:
                self._process.kill()
            except ProcessLookupError:
                pass
            finally:
                self._process = None

    @property
    def is_running(self) -> bool:
        """Check if a process is currently running."""
        return self._process is not None and self._process.returncode is None
