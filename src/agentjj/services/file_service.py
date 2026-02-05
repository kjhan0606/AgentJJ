"""File exploration service for providing context to Gemini."""

import os
from pathlib import Path
from typing import List, Optional, Tuple


class FileService:
    """Service for exploring files in the working directory."""

    # File extensions to include when reading content
    TEXT_EXTENSIONS = {
        ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".go", ".rs", ".c", ".cpp", ".h",
        ".html", ".css", ".scss", ".json", ".yaml", ".yml", ".toml", ".xml",
        ".md", ".txt", ".sh", ".bash", ".zsh", ".fish",
        ".sql", ".graphql", ".prisma",
        ".env.example", ".gitignore", ".dockerignore",
        "Dockerfile", "Makefile", "Cargo.toml", "package.json", "pyproject.toml",
    }

    # Directories to ignore
    IGNORE_DIRS = {
        ".git", ".svn", ".hg",
        "node_modules", "__pycache__", ".pytest_cache", ".mypy_cache",
        "venv", ".venv", "env", ".env",
        "dist", "build", ".next", ".nuxt",
        "target", "out", "bin", "obj",
        ".idea", ".vscode",
    }

    # Files to ignore
    IGNORE_FILES = {
        ".DS_Store", "Thumbs.db",
        "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
        "poetry.lock", "Cargo.lock",
    }

    def __init__(self, working_directory: Optional[str] = None):
        """Initialize the file service."""
        self._working_directory = working_directory or os.getcwd()

    @property
    def working_directory(self) -> str:
        """Get the current working directory."""
        return self._working_directory

    def set_working_directory(self, path: str) -> None:
        """Set the working directory."""
        self._working_directory = path

    def get_directory_tree(self, max_depth: int = 3, max_files: int = 100) -> str:
        """Get a tree representation of the directory structure.

        Args:
            max_depth: Maximum depth to traverse
            max_files: Maximum number of files to include

        Returns:
            A string representation of the directory tree
        """
        root = Path(self._working_directory)
        if not root.exists():
            return f"디렉토리가 존재하지 않습니다: {self._working_directory}"

        lines = [f"📁 {root.name}/"]
        file_count = [0]  # Use list to allow modification in nested function

        def _traverse(path: Path, prefix: str, depth: int) -> None:
            if depth > max_depth or file_count[0] >= max_files:
                return

            try:
                items = sorted(path.iterdir(), key=lambda x: (x.is_file(), x.name.lower()))
            except PermissionError:
                return

            # Filter items
            items = [
                item for item in items
                if item.name not in self.IGNORE_FILES
                and (item.is_file() or item.name not in self.IGNORE_DIRS)
            ]

            for i, item in enumerate(items):
                if file_count[0] >= max_files:
                    lines.append(f"{prefix}└── ... (더 많은 파일)")
                    return

                is_last = i == len(items) - 1
                connector = "└── " if is_last else "├── "
                next_prefix = prefix + ("    " if is_last else "│   ")

                if item.is_dir():
                    lines.append(f"{prefix}{connector}📁 {item.name}/")
                    _traverse(item, next_prefix, depth + 1)
                else:
                    file_count[0] += 1
                    size = self._format_size(item.stat().st_size)
                    lines.append(f"{prefix}{connector}📄 {item.name} ({size})")

        _traverse(root, "", 1)

        if file_count[0] >= max_files:
            lines.append(f"\n... 총 {file_count[0]}개 이상의 파일이 있습니다")

        return "\n".join(lines)

    def read_file(self, relative_path: str, max_lines: int = 200) -> Tuple[str, bool]:
        """Read a file's content.

        Args:
            relative_path: Path relative to working directory
            max_lines: Maximum number of lines to read

        Returns:
            Tuple of (content, truncated)
        """
        file_path = Path(self._working_directory) / relative_path

        if not file_path.exists():
            return f"파일이 존재하지 않습니다: {relative_path}", False

        if not file_path.is_file():
            return f"파일이 아닙니다: {relative_path}", False

        # Check if it's a text file
        suffix = file_path.suffix.lower()
        if suffix not in self.TEXT_EXTENSIONS and file_path.name not in self.TEXT_EXTENSIONS:
            return f"텍스트 파일이 아닙니다: {relative_path}", False

        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.readlines()

            truncated = len(lines) > max_lines
            if truncated:
                content = "".join(lines[:max_lines])
                content += f"\n\n... ({len(lines) - max_lines}줄 더 있음)"
            else:
                content = "".join(lines)

            return content, truncated

        except Exception as e:
            return f"파일 읽기 오류: {e}", False

    def get_file_list(self, pattern: str = "*", max_files: int = 50) -> List[str]:
        """Get a list of files matching a pattern.

        Args:
            pattern: Glob pattern to match
            max_files: Maximum number of files to return

        Returns:
            List of relative file paths
        """
        root = Path(self._working_directory)
        files = []

        for path in root.rglob(pattern):
            if path.is_file():
                # Skip ignored directories
                if any(ignored in path.parts for ignored in self.IGNORE_DIRS):
                    continue
                # Skip ignored files
                if path.name in self.IGNORE_FILES:
                    continue

                rel_path = path.relative_to(root)
                files.append(str(rel_path))

                if len(files) >= max_files:
                    break

        return files

    def get_context_for_gemini(self, include_tree: bool = True, include_files: Optional[List[str]] = None) -> str:
        """Generate a context string for Gemini about the working directory.

        Args:
            include_tree: Whether to include directory tree
            include_files: List of specific files to include content from

        Returns:
            Formatted context string
        """
        parts = [f"[작업 디렉토리 정보]\n경로: {self._working_directory}\n"]

        if include_tree:
            parts.append("디렉토리 구조:")
            parts.append(self.get_directory_tree())
            parts.append("")

        if include_files:
            parts.append("파일 내용:")
            for file_path in include_files[:5]:  # Limit to 5 files
                content, _ = self.read_file(file_path, max_lines=100)
                parts.append(f"\n--- {file_path} ---")
                parts.append(content)

        return "\n".join(parts)

    @staticmethod
    def _format_size(size: int) -> str:
        """Format file size in human readable format."""
        for unit in ["B", "KB", "MB", "GB"]:
            if size < 1024:
                return f"{size:.1f}{unit}" if unit != "B" else f"{size}{unit}"
            size /= 1024
        return f"{size:.1f}TB"
