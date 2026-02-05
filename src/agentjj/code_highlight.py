"""Code syntax highlighting support."""

from typing import Optional
from rich.syntax import Syntax
from rich.console import Console
from rich.text import Text


# Language detection by file extension
EXTENSION_TO_LANGUAGE = {
    ".py": "python",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "jsx",
    ".tsx": "tsx",
    ".java": "java",
    ".c": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".h": "c",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".go": "go",
    ".rs": "rust",
    ".rb": "ruby",
    ".php": "php",
    ".swift": "swift",
    ".kt": "kotlin",
    ".scala": "scala",
    ".r": "r",
    ".R": "r",
    ".sql": "sql",
    ".sh": "bash",
    ".bash": "bash",
    ".zsh": "zsh",
    ".fish": "fish",
    ".ps1": "powershell",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sass": "sass",
    ".less": "less",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".xml": "xml",
    ".md": "markdown",
    ".markdown": "markdown",
    ".rst": "rst",
    ".tex": "latex",
    ".lua": "lua",
    ".pl": "perl",
    ".pm": "perl",
    ".ex": "elixir",
    ".exs": "elixir",
    ".erl": "erlang",
    ".hrl": "erlang",
    ".clj": "clojure",
    ".cljs": "clojure",
    ".hs": "haskell",
    ".ml": "ocaml",
    ".mli": "ocaml",
    ".fs": "fsharp",
    ".fsx": "fsharp",
    ".nim": "nim",
    ".v": "v",
    ".zig": "zig",
    ".d": "d",
    ".dart": "dart",
    ".vue": "vue",
    ".svelte": "svelte",
    ".graphql": "graphql",
    ".gql": "graphql",
    ".proto": "protobuf",
    ".toml": "toml",
    ".ini": "ini",
    ".cfg": "ini",
    ".conf": "nginx",
    ".dockerfile": "dockerfile",
    ".tf": "terraform",
    ".hcl": "hcl",
    ".cmake": "cmake",
    ".make": "make",
    ".makefile": "make",
    ".gradle": "groovy",
    ".groovy": "groovy",
}

# Language aliases
LANGUAGE_ALIASES = {
    "python3": "python",
    "py": "python",
    "js": "javascript",
    "ts": "typescript",
    "c++": "cpp",
    "c#": "csharp",
    "shell": "bash",
    "sh": "bash",
}


def detect_language(filename: str) -> str:
    """Detect programming language from filename."""
    import os

    # Check if filename is a known config file
    basename = os.path.basename(filename).lower()
    if basename == "dockerfile":
        return "dockerfile"
    if basename == "makefile":
        return "make"
    if basename.startswith("."):
        # Dotfiles
        if basename in (".bashrc", ".bash_profile", ".zshrc"):
            return "bash"
        if basename == ".gitignore":
            return "gitignore"

    # Get extension
    _, ext = os.path.splitext(filename)
    ext = ext.lower()

    return EXTENSION_TO_LANGUAGE.get(ext, "text")


def normalize_language(language: str) -> str:
    """Normalize language name."""
    lang = language.lower().strip()
    return LANGUAGE_ALIASES.get(lang, lang)


class CodeHighlighter:
    """Code syntax highlighter using Rich."""

    def __init__(
        self,
        theme: str = "monokai",
        line_numbers: bool = True,
        word_wrap: bool = True,
    ):
        """Initialize the highlighter."""
        self.theme = theme
        self.line_numbers = line_numbers
        self.word_wrap = word_wrap
        self._console = Console(force_terminal=True)

    def highlight(
        self,
        code: str,
        language: Optional[str] = None,
        filename: Optional[str] = None,
        start_line: int = 1,
        highlight_lines: Optional[set[int]] = None,
    ) -> Syntax:
        """
        Highlight code and return Rich Syntax object.

        Args:
            code: Source code to highlight
            language: Programming language (auto-detected if None)
            filename: Filename for language detection
            start_line: Starting line number
            highlight_lines: Set of line numbers to highlight

        Returns:
            Rich Syntax object
        """
        # Detect language
        if language:
            lang = normalize_language(language)
        elif filename:
            lang = detect_language(filename)
        else:
            lang = "text"

        return Syntax(
            code,
            lang,
            theme=self.theme,
            line_numbers=self.line_numbers,
            word_wrap=self.word_wrap,
            start_line=start_line,
            highlight_lines=highlight_lines,
        )

    def highlight_file(
        self,
        filepath: str,
        start_line: int = 1,
        end_line: Optional[int] = None,
        highlight_lines: Optional[set[int]] = None,
    ) -> Optional[Syntax]:
        """
        Highlight a file.

        Args:
            filepath: Path to the file
            start_line: Starting line (1-indexed)
            end_line: Ending line (inclusive, None for all)
            highlight_lines: Set of line numbers to highlight

        Returns:
            Rich Syntax object or None if file can't be read
        """
        try:
            with open(filepath, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()
        except Exception:
            return None

        # Extract line range
        if end_line is None:
            end_line = len(lines)

        selected_lines = lines[start_line - 1:end_line]
        code = "".join(selected_lines)

        return self.highlight(
            code,
            filename=filepath,
            start_line=start_line,
            highlight_lines=highlight_lines,
        )

    def to_text(
        self,
        code: str,
        language: Optional[str] = None,
        filename: Optional[str] = None,
    ) -> Text:
        """
        Highlight code and return Rich Text object.

        Useful for embedding in other Rich renderables.
        """
        syntax = self.highlight(code, language, filename)

        with self._console.capture() as capture:
            self._console.print(syntax)

        return Text.from_ansi(capture.get())

    def set_theme(self, theme: str) -> None:
        """Change the highlight theme."""
        self.theme = theme

    def get_available_themes(self) -> list[str]:
        """Get list of available themes."""
        from pygments.styles import get_all_styles
        return list(get_all_styles())


# Default highlighter instance
_highlighter: Optional[CodeHighlighter] = None


def get_highlighter() -> CodeHighlighter:
    """Get the default highlighter instance."""
    global _highlighter
    if _highlighter is None:
        _highlighter = CodeHighlighter()
    return _highlighter


def highlight_code(
    code: str,
    language: Optional[str] = None,
    filename: Optional[str] = None,
) -> Syntax:
    """Convenience function to highlight code."""
    return get_highlighter().highlight(code, language, filename)


def highlight_file(filepath: str) -> Optional[Syntax]:
    """Convenience function to highlight a file."""
    return get_highlighter().highlight_file(filepath)
