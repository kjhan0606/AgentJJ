"""Vim-style keybindings and editing mode."""

from enum import Enum, auto
from dataclasses import dataclass, field
from typing import Optional, Callable, Any


class VimMode(Enum):
    """Vim editing modes."""
    NORMAL = auto()
    INSERT = auto()
    VISUAL = auto()
    COMMAND = auto()


@dataclass
class VimState:
    """Current Vim state."""
    mode: VimMode = VimMode.NORMAL
    command_buffer: str = ""
    count: int = 0
    register: str = '"'
    last_search: str = ""
    last_command: str = ""
    visual_start: int = 0
    visual_end: int = 0

    def reset_count(self) -> None:
        """Reset the count accumulator."""
        self.count = 0

    def add_digit(self, digit: str) -> None:
        """Add a digit to the count."""
        if digit.isdigit():
            self.count = self.count * 10 + int(digit)

    def get_count(self, default: int = 1) -> int:
        """Get the current count or default."""
        return self.count if self.count > 0 else default


class VimKeyHandler:
    """Handler for Vim-style key bindings."""

    # Normal mode commands
    MOTION_KEYS = {
        "h": "left",
        "j": "down",
        "k": "up",
        "l": "right",
        "w": "word_forward",
        "b": "word_back",
        "e": "word_end",
        "0": "line_start",
        "$": "line_end",
        "^": "line_first_char",
        "gg": "document_start",
        "G": "document_end",
        "{": "paragraph_up",
        "}": "paragraph_down",
    }

    ACTION_KEYS = {
        "i": "insert",
        "I": "insert_line_start",
        "a": "append",
        "A": "append_line_end",
        "o": "open_below",
        "O": "open_above",
        "x": "delete_char",
        "X": "delete_char_before",
        "dd": "delete_line",
        "yy": "yank_line",
        "p": "paste_after",
        "P": "paste_before",
        "u": "undo",
        "ctrl+r": "redo",
        "r": "replace_char",
        "~": "toggle_case",
        ".": "repeat",
        "n": "search_next",
        "N": "search_prev",
        "/": "search_forward",
        "?": "search_backward",
        ":": "command_mode",
        "v": "visual_mode",
        "V": "visual_line_mode",
        "escape": "normal_mode",
    }

    def __init__(
        self,
        on_motion: Optional[Callable[[str, int], None]] = None,
        on_action: Optional[Callable[[str, int], None]] = None,
        on_mode_change: Optional[Callable[[VimMode], None]] = None,
        on_command: Optional[Callable[[str], None]] = None,
    ):
        """Initialize the handler."""
        self.state = VimState()
        self.on_motion = on_motion
        self.on_action = on_action
        self.on_mode_change = on_mode_change
        self.on_command = on_command
        self._pending_key: str = ""

    def handle_key(self, key: str) -> bool:
        """
        Handle a key press.

        Returns True if the key was consumed.
        """
        if self.state.mode == VimMode.NORMAL:
            return self._handle_normal_mode(key)
        elif self.state.mode == VimMode.INSERT:
            return self._handle_insert_mode(key)
        elif self.state.mode == VimMode.VISUAL:
            return self._handle_visual_mode(key)
        elif self.state.mode == VimMode.COMMAND:
            return self._handle_command_mode(key)
        return False

    def _handle_normal_mode(self, key: str) -> bool:
        """Handle key in normal mode."""
        # Check for count prefix
        if key.isdigit() and (key != "0" or self.state.count > 0):
            self.state.add_digit(key)
            return True

        # Check for two-character commands
        combined = self._pending_key + key
        self._pending_key = ""

        # Check motions
        if combined in self.MOTION_KEYS:
            motion = self.MOTION_KEYS[combined]
            count = self.state.get_count()
            self.state.reset_count()
            if self.on_motion:
                self.on_motion(motion, count)
            return True

        # Check actions
        if combined in self.ACTION_KEYS:
            action = self.ACTION_KEYS[combined]
            count = self.state.get_count()
            self.state.reset_count()
            self._execute_action(action, count)
            return True

        # Check for pending two-char command
        if key in ("g", "d", "y", "c", "z", "Z"):
            self._pending_key = key
            return True

        # Single char motions
        if key in self.MOTION_KEYS:
            motion = self.MOTION_KEYS[key]
            count = self.state.get_count()
            self.state.reset_count()
            if self.on_motion:
                self.on_motion(motion, count)
            return True

        # Single char actions
        if key in self.ACTION_KEYS:
            action = self.ACTION_KEYS[key]
            count = self.state.get_count()
            self.state.reset_count()
            self._execute_action(action, count)
            return True

        return False

    def _handle_insert_mode(self, key: str) -> bool:
        """Handle key in insert mode."""
        if key == "escape":
            self._set_mode(VimMode.NORMAL)
            return True
        # Let other keys pass through for normal text input
        return False

    def _handle_visual_mode(self, key: str) -> bool:
        """Handle key in visual mode."""
        if key == "escape":
            self._set_mode(VimMode.NORMAL)
            return True

        # Visual mode motions
        if key in self.MOTION_KEYS:
            motion = self.MOTION_KEYS[key]
            count = self.state.get_count()
            self.state.reset_count()
            if self.on_motion:
                self.on_motion(motion, count)
            return True

        # Visual mode actions
        visual_actions = {"d": "delete_selection", "y": "yank_selection", "c": "change_selection"}
        if key in visual_actions:
            if self.on_action:
                self.on_action(visual_actions[key], 1)
            self._set_mode(VimMode.NORMAL)
            return True

        return False

    def _handle_command_mode(self, key: str) -> bool:
        """Handle key in command mode."""
        if key == "escape":
            self.state.command_buffer = ""
            self._set_mode(VimMode.NORMAL)
            return True

        if key == "enter":
            command = self.state.command_buffer
            self.state.command_buffer = ""
            self.state.last_command = command
            self._set_mode(VimMode.NORMAL)
            if self.on_command:
                self.on_command(command)
            return True

        if key == "backspace":
            if self.state.command_buffer:
                self.state.command_buffer = self.state.command_buffer[:-1]
            else:
                self._set_mode(VimMode.NORMAL)
            return True

        # Add character to command buffer
        if len(key) == 1:
            self.state.command_buffer += key
            return True

        return False

    def _execute_action(self, action: str, count: int) -> None:
        """Execute an action."""
        if action == "insert":
            self._set_mode(VimMode.INSERT)
        elif action == "insert_line_start":
            if self.on_motion:
                self.on_motion("line_first_char", 1)
            self._set_mode(VimMode.INSERT)
        elif action == "append":
            if self.on_motion:
                self.on_motion("right", 1)
            self._set_mode(VimMode.INSERT)
        elif action == "append_line_end":
            if self.on_motion:
                self.on_motion("line_end", 1)
            self._set_mode(VimMode.INSERT)
        elif action == "visual_mode":
            self._set_mode(VimMode.VISUAL)
        elif action == "visual_line_mode":
            self._set_mode(VimMode.VISUAL)
            # Mark whole line
        elif action == "command_mode":
            self._set_mode(VimMode.COMMAND)
        elif action == "search_forward":
            self._set_mode(VimMode.COMMAND)
            self.state.command_buffer = "/"
        elif action == "search_backward":
            self._set_mode(VimMode.COMMAND)
            self.state.command_buffer = "?"
        elif action == "normal_mode":
            self._set_mode(VimMode.NORMAL)
        else:
            if self.on_action:
                self.on_action(action, count)

    def _set_mode(self, mode: VimMode) -> None:
        """Change the current mode."""
        if mode != self.state.mode:
            self.state.mode = mode
            if self.on_mode_change:
                self.on_mode_change(mode)

    @property
    def mode(self) -> VimMode:
        """Get current mode."""
        return self.state.mode

    def get_status(self) -> str:
        """Get status line text."""
        mode_names = {
            VimMode.NORMAL: "NORMAL",
            VimMode.INSERT: "-- INSERT --",
            VimMode.VISUAL: "-- VISUAL --",
            VimMode.COMMAND: ":",
        }

        status = mode_names.get(self.state.mode, "")

        if self.state.mode == VimMode.COMMAND:
            status = ":" + self.state.command_buffer
        elif self.state.count > 0:
            status += f" {self.state.count}"
        elif self._pending_key:
            status += f" {self._pending_key}"

        return status


class VimCommandParser:
    """Parser for Vim ex commands."""

    COMMANDS = {
        "w": "write",
        "write": "write",
        "q": "quit",
        "quit": "quit",
        "wq": "write_quit",
        "x": "write_quit",
        "q!": "force_quit",
        "e": "edit",
        "edit": "edit",
        "sp": "split",
        "split": "split",
        "vsp": "vsplit",
        "vsplit": "vsplit",
        "bn": "buffer_next",
        "bp": "buffer_prev",
        "bd": "buffer_delete",
        "set": "set_option",
        "noh": "no_highlight",
        "nohlsearch": "no_highlight",
    }

    @classmethod
    def parse(cls, command: str) -> tuple[str, list[str]]:
        """
        Parse a command string.

        Returns (command_name, args) tuple.
        """
        command = command.strip()

        # Handle search
        if command.startswith("/"):
            return ("search_forward", [command[1:]])
        if command.startswith("?"):
            return ("search_backward", [command[1:]])

        # Handle line number
        if command.isdigit():
            return ("goto_line", [command])

        # Handle range commands (like :1,10d)
        # For now, just split by space
        parts = command.split(None, 1)
        cmd = parts[0] if parts else ""
        args = parts[1].split() if len(parts) > 1 else []

        # Look up command
        action = cls.COMMANDS.get(cmd, "unknown")

        return (action, args)
