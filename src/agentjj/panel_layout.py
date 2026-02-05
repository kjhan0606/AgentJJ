"""Panel layout and resize management."""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Optional, Callable


class SplitDirection(Enum):
    """Direction for split views."""
    HORIZONTAL = auto()  # Side by side
    VERTICAL = auto()    # Stacked


class PanelId(Enum):
    """Identifiers for main panels."""
    CLAUDE = "claude"
    GEMINI = "gemini"
    INSTRUCTION = "instruction"


@dataclass
class PanelSize:
    """Size configuration for a panel."""
    width: int = 50  # Percentage (1-99)
    height: int = 100  # Percentage (1-99)
    min_width: int = 20
    min_height: int = 20
    max_width: int = 80
    max_height: int = 80


@dataclass
class LayoutState:
    """Current layout state."""
    split_direction: SplitDirection = SplitDirection.HORIZONTAL
    claude_size: int = 50  # Percentage for Claude panel
    instruction_visible: bool = True
    instruction_size: int = 30  # Percentage for instruction panel (when vertical)
    focused_panel: PanelId = PanelId.GEMINI


class LayoutManager:
    """Manager for panel layout and resizing."""

    MIN_SIZE = 20
    MAX_SIZE = 80
    RESIZE_STEP = 5

    def __init__(
        self,
        on_layout_change: Optional[Callable[[LayoutState], None]] = None
    ):
        """Initialize the layout manager."""
        self.state = LayoutState()
        self.on_layout_change = on_layout_change
        self._saved_layouts: dict[str, LayoutState] = {}

    def _notify_change(self) -> None:
        """Notify listeners of layout change."""
        if self.on_layout_change:
            self.on_layout_change(self.state)

    def toggle_split_direction(self) -> SplitDirection:
        """Toggle between horizontal and vertical split."""
        if self.state.split_direction == SplitDirection.HORIZONTAL:
            self.state.split_direction = SplitDirection.VERTICAL
        else:
            self.state.split_direction = SplitDirection.HORIZONTAL
        self._notify_change()
        return self.state.split_direction

    def set_split_direction(self, direction: SplitDirection) -> None:
        """Set the split direction."""
        self.state.split_direction = direction
        self._notify_change()

    def resize_claude_panel(self, delta: int) -> int:
        """
        Resize Claude panel by delta percentage.

        Returns the new size.
        """
        new_size = self.state.claude_size + delta
        new_size = max(self.MIN_SIZE, min(self.MAX_SIZE, new_size))
        self.state.claude_size = new_size
        self._notify_change()
        return new_size

    def set_claude_size(self, size: int) -> None:
        """Set Claude panel size directly."""
        self.state.claude_size = max(self.MIN_SIZE, min(self.MAX_SIZE, size))
        self._notify_change()

    def expand_claude(self) -> int:
        """Expand Claude panel by one step."""
        return self.resize_claude_panel(self.RESIZE_STEP)

    def shrink_claude(self) -> int:
        """Shrink Claude panel by one step."""
        return self.resize_claude_panel(-self.RESIZE_STEP)

    def expand_gemini(self) -> int:
        """Expand Gemini panel (shrink Claude)."""
        return self.shrink_claude()

    def shrink_gemini(self) -> int:
        """Shrink Gemini panel (expand Claude)."""
        return self.expand_claude()

    def toggle_instruction_panel(self) -> bool:
        """Toggle instruction panel visibility."""
        self.state.instruction_visible = not self.state.instruction_visible
        self._notify_change()
        return self.state.instruction_visible

    def show_instruction_panel(self) -> None:
        """Show the instruction panel."""
        self.state.instruction_visible = True
        self._notify_change()

    def hide_instruction_panel(self) -> None:
        """Hide the instruction panel."""
        self.state.instruction_visible = False
        self._notify_change()

    def resize_instruction_panel(self, delta: int) -> int:
        """Resize instruction panel height (for vertical split)."""
        new_size = self.state.instruction_size + delta
        new_size = max(10, min(50, new_size))
        self.state.instruction_size = new_size
        self._notify_change()
        return new_size

    def focus_panel(self, panel: PanelId) -> None:
        """Set the focused panel."""
        self.state.focused_panel = panel
        self._notify_change()

    def focus_next(self) -> PanelId:
        """Focus the next panel in cycle."""
        panels = [PanelId.CLAUDE, PanelId.GEMINI]
        if self.state.instruction_visible:
            panels.append(PanelId.INSTRUCTION)

        try:
            idx = panels.index(self.state.focused_panel)
            next_idx = (idx + 1) % len(panels)
            self.state.focused_panel = panels[next_idx]
        except ValueError:
            self.state.focused_panel = PanelId.GEMINI

        self._notify_change()
        return self.state.focused_panel

    def focus_prev(self) -> PanelId:
        """Focus the previous panel in cycle."""
        panels = [PanelId.CLAUDE, PanelId.GEMINI]
        if self.state.instruction_visible:
            panels.append(PanelId.INSTRUCTION)

        try:
            idx = panels.index(self.state.focused_panel)
            prev_idx = (idx - 1) % len(panels)
            self.state.focused_panel = panels[prev_idx]
        except ValueError:
            self.state.focused_panel = PanelId.GEMINI

        self._notify_change()
        return self.state.focused_panel

    def save_layout(self, name: str) -> None:
        """Save current layout with a name."""
        self._saved_layouts[name] = LayoutState(
            split_direction=self.state.split_direction,
            claude_size=self.state.claude_size,
            instruction_visible=self.state.instruction_visible,
            instruction_size=self.state.instruction_size,
            focused_panel=self.state.focused_panel,
        )

    def load_layout(self, name: str) -> bool:
        """Load a saved layout."""
        if name in self._saved_layouts:
            saved = self._saved_layouts[name]
            self.state.split_direction = saved.split_direction
            self.state.claude_size = saved.claude_size
            self.state.instruction_visible = saved.instruction_visible
            self.state.instruction_size = saved.instruction_size
            self.state.focused_panel = saved.focused_panel
            self._notify_change()
            return True
        return False

    def reset_layout(self) -> None:
        """Reset to default layout."""
        self.state = LayoutState()
        self._notify_change()

    def get_css_sizes(self) -> dict[str, str]:
        """Get CSS size values for panels."""
        claude_size = self.state.claude_size
        gemini_size = 100 - claude_size

        if self.state.split_direction == SplitDirection.HORIZONTAL:
            return {
                "claude_width": f"{claude_size}%",
                "claude_height": "100%",
                "gemini_width": f"{gemini_size}%",
                "gemini_height": "100%",
            }
        else:
            return {
                "claude_width": "100%",
                "claude_height": f"{claude_size}%",
                "gemini_width": "100%",
                "gemini_height": f"{gemini_size}%",
            }

    def equal_split(self) -> None:
        """Set equal 50/50 split."""
        self.state.claude_size = 50
        self._notify_change()

    def maximize_claude(self) -> None:
        """Maximize Claude panel."""
        self.state.claude_size = self.MAX_SIZE
        self._notify_change()

    def maximize_gemini(self) -> None:
        """Maximize Gemini panel."""
        self.state.claude_size = self.MIN_SIZE
        self._notify_change()


# Default layout manager instance
_layout_manager: Optional[LayoutManager] = None


def get_layout_manager() -> LayoutManager:
    """Get the default layout manager."""
    global _layout_manager
    if _layout_manager is None:
        _layout_manager = LayoutManager()
    return _layout_manager
