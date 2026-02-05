"""Diff viewer for comparing file changes."""

import difflib
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import List, Optional, Tuple


class DiffLineType(Enum):
    """Type of diff line."""
    CONTEXT = "context"
    ADDED = "added"
    REMOVED = "removed"
    HEADER = "header"
    HUNK = "hunk"


@dataclass
class DiffLine:
    """A single line in a diff."""
    type: DiffLineType
    content: str
    old_line_num: Optional[int] = None
    new_line_num: Optional[int] = None


@dataclass
class DiffHunk:
    """A hunk in a diff (a section of changes)."""
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: List[DiffLine]


@dataclass
class FileDiff:
    """Diff between two versions of a file."""
    old_path: str
    new_path: str
    hunks: List[DiffHunk]
    old_content: str
    new_content: str
    is_binary: bool = False
    is_new_file: bool = False
    is_deleted: bool = False

    @property
    def additions(self) -> int:
        """Count of added lines."""
        return sum(
            1 for hunk in self.hunks
            for line in hunk.lines
            if line.type == DiffLineType.ADDED
        )

    @property
    def deletions(self) -> int:
        """Count of deleted lines."""
        return sum(
            1 for hunk in self.hunks
            for line in hunk.lines
            if line.type == DiffLineType.REMOVED
        )


class DiffGenerator:
    """Generator for file diffs."""

    def __init__(self, context_lines: int = 3):
        """Initialize the generator.

        Args:
            context_lines: Number of context lines around changes
        """
        self.context_lines = context_lines

    def generate_diff(
        self,
        old_content: str,
        new_content: str,
        old_path: str = "original",
        new_path: str = "modified"
    ) -> FileDiff:
        """Generate diff between two strings.

        Args:
            old_content: Original content
            new_content: Modified content
            old_path: Label for original
            new_path: Label for modified

        Returns:
            FileDiff object
        """
        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)

        # Generate unified diff
        diff_lines = list(difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=old_path,
            tofile=new_path,
            n=self.context_lines
        ))

        hunks = self._parse_hunks(diff_lines)

        return FileDiff(
            old_path=old_path,
            new_path=new_path,
            hunks=hunks,
            old_content=old_content,
            new_content=new_content,
            is_new_file=not old_content,
            is_deleted=not new_content,
        )

    def generate_file_diff(
        self,
        old_path: str,
        new_path: str
    ) -> Optional[FileDiff]:
        """Generate diff between two files.

        Args:
            old_path: Path to original file
            new_path: Path to modified file

        Returns:
            FileDiff object or None if files can't be read
        """
        try:
            old_content = Path(old_path).read_text() if Path(old_path).exists() else ""
            new_content = Path(new_path).read_text() if Path(new_path).exists() else ""

            return self.generate_diff(
                old_content,
                new_content,
                old_path,
                new_path
            )
        except Exception:
            return None

    def _parse_hunks(self, diff_lines: List[str]) -> List[DiffHunk]:
        """Parse diff lines into hunks."""
        hunks = []
        current_hunk = None
        old_line = 0
        new_line = 0

        for line in diff_lines:
            if line.startswith('@@'):
                # Parse hunk header
                if current_hunk:
                    hunks.append(current_hunk)

                # Extract line numbers from @@ -old_start,old_count +new_start,new_count @@
                import re
                match = re.match(r'@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@', line)
                if match:
                    old_start = int(match.group(1))
                    old_count = int(match.group(2) or 1)
                    new_start = int(match.group(3))
                    new_count = int(match.group(4) or 1)

                    current_hunk = DiffHunk(
                        old_start=old_start,
                        old_count=old_count,
                        new_start=new_start,
                        new_count=new_count,
                        lines=[DiffLine(DiffLineType.HUNK, line.rstrip())]
                    )
                    old_line = old_start
                    new_line = new_start

            elif line.startswith('---') or line.startswith('+++'):
                # File headers
                if current_hunk is None:
                    continue

            elif current_hunk:
                if line.startswith('+'):
                    current_hunk.lines.append(DiffLine(
                        DiffLineType.ADDED,
                        line[1:].rstrip(),
                        new_line_num=new_line
                    ))
                    new_line += 1
                elif line.startswith('-'):
                    current_hunk.lines.append(DiffLine(
                        DiffLineType.REMOVED,
                        line[1:].rstrip(),
                        old_line_num=old_line
                    ))
                    old_line += 1
                elif line.startswith(' '):
                    current_hunk.lines.append(DiffLine(
                        DiffLineType.CONTEXT,
                        line[1:].rstrip(),
                        old_line_num=old_line,
                        new_line_num=new_line
                    ))
                    old_line += 1
                    new_line += 1

        if current_hunk:
            hunks.append(current_hunk)

        return hunks


class DiffFormatter:
    """Formatter for displaying diffs."""

    def __init__(self, show_line_numbers: bool = True):
        """Initialize the formatter."""
        self.show_line_numbers = show_line_numbers

    def format_unified(self, diff: FileDiff) -> str:
        """Format diff in unified format."""
        lines = [
            f"--- {diff.old_path}",
            f"+++ {diff.new_path}",
        ]

        for hunk in diff.hunks:
            lines.append(
                f"@@ -{hunk.old_start},{hunk.old_count} "
                f"+{hunk.new_start},{hunk.new_count} @@"
            )

            for line in hunk.lines:
                if line.type == DiffLineType.HUNK:
                    continue
                elif line.type == DiffLineType.ADDED:
                    lines.append(f"+{line.content}")
                elif line.type == DiffLineType.REMOVED:
                    lines.append(f"-{line.content}")
                else:
                    lines.append(f" {line.content}")

        return "\n".join(lines)

    def format_side_by_side(
        self,
        diff: FileDiff,
        width: int = 80
    ) -> str:
        """Format diff in side-by-side format."""
        half_width = (width - 3) // 2  # 3 for separator
        lines = []

        # Header
        old_header = f"--- {diff.old_path}"[:half_width]
        new_header = f"+++ {diff.new_path}"[:half_width]
        lines.append(f"{old_header:<{half_width}} | {new_header}")
        lines.append("-" * width)

        for hunk in diff.hunks:
            old_lines = []
            new_lines = []

            for line in hunk.lines:
                if line.type == DiffLineType.HUNK:
                    continue
                elif line.type == DiffLineType.CONTEXT:
                    old_lines.append((" ", line.content))
                    new_lines.append((" ", line.content))
                elif line.type == DiffLineType.REMOVED:
                    old_lines.append(("-", line.content))
                elif line.type == DiffLineType.ADDED:
                    new_lines.append(("+", line.content))

            # Align old and new lines
            max_len = max(len(old_lines), len(new_lines))
            old_lines.extend([("", "")] * (max_len - len(old_lines)))
            new_lines.extend([("", "")] * (max_len - len(new_lines)))

            for (old_mark, old_content), (new_mark, new_content) in zip(old_lines, new_lines):
                old_text = f"{old_mark}{old_content}"[:half_width]
                new_text = f"{new_mark}{new_content}"[:half_width]
                lines.append(f"{old_text:<{half_width}} | {new_text}")

        return "\n".join(lines)

    def format_rich(self, diff: FileDiff) -> str:
        """Format diff with rich markup for terminal display."""
        lines = [
            f"[bold]--- {diff.old_path}[/bold]",
            f"[bold]+++ {diff.new_path}[/bold]",
            "",
        ]

        for hunk in diff.hunks:
            lines.append(
                f"[cyan]@@ -{hunk.old_start},{hunk.old_count} "
                f"+{hunk.new_start},{hunk.new_count} @@[/cyan]"
            )

            for line in hunk.lines:
                if line.type == DiffLineType.HUNK:
                    continue
                elif line.type == DiffLineType.ADDED:
                    lines.append(f"[green]+{line.content}[/green]")
                elif line.type == DiffLineType.REMOVED:
                    lines.append(f"[red]-{line.content}[/red]")
                else:
                    lines.append(f" {line.content}")

        # Summary
        lines.append("")
        lines.append(
            f"[dim]{diff.additions} additions, {diff.deletions} deletions[/dim]"
        )

        return "\n".join(lines)

    def format_stats(self, diff: FileDiff) -> str:
        """Format diff statistics."""
        add_bar = "+" * min(diff.additions, 30)
        del_bar = "-" * min(diff.deletions, 30)

        return (
            f"{diff.new_path}\n"
            f"  [green]{add_bar}[/green][red]{del_bar}[/red] "
            f"+{diff.additions} -{diff.deletions}"
        )


class DiffViewer:
    """Convenience class for viewing file diffs."""

    def __init__(self):
        """Initialize the diff viewer."""
        self.generator = DiffGenerator()
        self.formatter = DiffFormatter()

    def compare_files(self, file1: str, file2: str) -> str:
        """Compare two files and return formatted diff.

        Args:
            file1: Path to first file
            file2: Path to second file

        Returns:
            Formatted diff string with rich markup
        """
        diff = self.generator.generate_file_diff(file1, file2)
        if diff:
            return self.formatter.format_rich(diff)
        return "[red]Error: Could not generate diff[/red]"

    def compare_strings(
        self,
        old_content: str,
        new_content: str,
        old_label: str = "original",
        new_label: str = "modified"
    ) -> str:
        """Compare two strings and return formatted diff.

        Args:
            old_content: Original content
            new_content: Modified content
            old_label: Label for original
            new_label: Label for modified

        Returns:
            Formatted diff string with rich markup
        """
        diff = self.generator.generate_diff(
            old_content, new_content, old_label, new_label
        )
        return self.formatter.format_rich(diff)


# Global instance
_diff_viewer: Optional[DiffViewer] = None


def get_diff_viewer() -> DiffViewer:
    """Get the global diff viewer instance."""
    global _diff_viewer
    if _diff_viewer is None:
        _diff_viewer = DiffViewer()
    return _diff_viewer
