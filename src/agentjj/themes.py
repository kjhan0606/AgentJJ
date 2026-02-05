"""Theme system for AgentJJ."""

from dataclasses import dataclass
from typing import Dict

# Theme definitions
THEMES: Dict[str, Dict[str, str]] = {
    "default": {
        "name": "Default",
        "primary": "#0178D4",
        "secondary": "#5E5E5E",
        "accent": "#FFD700",
        "background": "#1E1E1E",
        "surface": "#252526",
        "error": "#F44747",
        "success": "#4EC9B0",
        "warning": "#CE9178",
        "text": "#CCCCCC",
        "text_muted": "#808080",
    },
    "cyberpunk": {
        "name": "Cyberpunk",
        "primary": "#FF00FF",
        "secondary": "#00FFFF",
        "accent": "#FFFF00",
        "background": "#0D0221",
        "surface": "#1A0533",
        "error": "#FF0055",
        "success": "#00FF88",
        "warning": "#FF8800",
        "text": "#FFFFFF",
        "text_muted": "#AA00AA",
    },
    "monokai": {
        "name": "Monokai",
        "primary": "#F92672",
        "secondary": "#66D9EF",
        "accent": "#E6DB74",
        "background": "#272822",
        "surface": "#3E3D32",
        "error": "#F92672",
        "success": "#A6E22E",
        "warning": "#FD971F",
        "text": "#F8F8F2",
        "text_muted": "#75715E",
    },
    "dracula": {
        "name": "Dracula",
        "primary": "#BD93F9",
        "secondary": "#FF79C6",
        "accent": "#F1FA8C",
        "background": "#282A36",
        "surface": "#44475A",
        "error": "#FF5555",
        "success": "#50FA7B",
        "warning": "#FFB86C",
        "text": "#F8F8F2",
        "text_muted": "#6272A4",
    },
    "nord": {
        "name": "Nord",
        "primary": "#88C0D0",
        "secondary": "#81A1C1",
        "accent": "#EBCB8B",
        "background": "#2E3440",
        "surface": "#3B4252",
        "error": "#BF616A",
        "success": "#A3BE8C",
        "warning": "#D08770",
        "text": "#ECEFF4",
        "text_muted": "#4C566A",
    },
    "matrix": {
        "name": "Matrix",
        "primary": "#00FF00",
        "secondary": "#008800",
        "accent": "#00FF00",
        "background": "#000000",
        "surface": "#001100",
        "error": "#FF0000",
        "success": "#00FF00",
        "warning": "#FFFF00",
        "text": "#00FF00",
        "text_muted": "#006600",
    },
    "ocean": {
        "name": "Ocean",
        "primary": "#6699CC",
        "secondary": "#5FB3B3",
        "accent": "#FAC863",
        "background": "#1B2B34",
        "surface": "#343D46",
        "error": "#EC5F67",
        "success": "#99C794",
        "warning": "#F99157",
        "text": "#D8DEE9",
        "text_muted": "#65737E",
    },
    "light": {
        "name": "Light",
        "primary": "#0366D6",
        "secondary": "#6F42C1",
        "accent": "#E36209",
        "background": "#FFFFFF",
        "surface": "#F6F8FA",
        "error": "#CB2431",
        "success": "#28A745",
        "warning": "#F9C513",
        "text": "#24292E",
        "text_muted": "#6A737D",
    },
}


def get_theme_css(theme_name: str) -> str:
    """Generate CSS for a theme."""
    theme = THEMES.get(theme_name, THEMES["default"])

    return f"""
    $primary: {theme['primary']};
    $secondary: {theme['secondary']};
    $accent: {theme['accent']};
    $background: {theme['background']};
    $surface: {theme['surface']};
    $error: {theme['error']};
    $success: {theme['success']};
    $warning: {theme['warning']};
    $text: {theme['text']};
    $text-muted: {theme['text_muted']};

    Screen {{
        background: {theme['background']};
    }}
    """


def get_theme_names() -> list:
    """Get list of available theme names."""
    return list(THEMES.keys())


def get_theme(name: str) -> Dict[str, str]:
    """Get theme by name."""
    return THEMES.get(name, THEMES["default"])
