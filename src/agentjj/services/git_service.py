"""Git integration service."""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Tuple

try:
    import git
    from git import Repo, InvalidGitRepositoryError
    GIT_AVAILABLE = True
except ImportError:
    GIT_AVAILABLE = False


@dataclass
class GitStatus:
    """Git repository status."""
    is_repo: bool = False
    branch: str = ""
    modified: List[str] = None
    staged: List[str] = None
    untracked: List[str] = None
    ahead: int = 0
    behind: int = 0
    has_changes: bool = False

    def __post_init__(self):
        if self.modified is None:
            self.modified = []
        if self.staged is None:
            self.staged = []
        if self.untracked is None:
            self.untracked = []


@dataclass
class GitCommit:
    """A git commit."""
    sha: str
    message: str
    author: str
    date: datetime


class GitService:
    """Service for Git operations."""

    def __init__(self, working_directory: str):
        """Initialize the Git service."""
        self.working_directory = Path(working_directory)
        self._repo: Optional["Repo"] = None
        self._init_repo()

    def _init_repo(self) -> None:
        """Initialize the git repository."""
        if not GIT_AVAILABLE:
            return

        try:
            self._repo = Repo(self.working_directory, search_parent_directories=True)
        except InvalidGitRepositoryError:
            self._repo = None

    def set_working_directory(self, path: str) -> None:
        """Set the working directory."""
        self.working_directory = Path(path)
        self._init_repo()

    @property
    def is_available(self) -> bool:
        """Check if Git is available."""
        return GIT_AVAILABLE and self._repo is not None

    def get_status(self) -> GitStatus:
        """Get the current git status."""
        if not self.is_available:
            return GitStatus()

        try:
            status = GitStatus(is_repo=True)
            status.branch = self._repo.active_branch.name

            # Get changed files
            status.modified = [item.a_path for item in self._repo.index.diff(None)]
            status.staged = [item.a_path for item in self._repo.index.diff("HEAD")]
            status.untracked = self._repo.untracked_files

            status.has_changes = bool(
                status.modified or status.staged or status.untracked
            )

            # Get ahead/behind
            try:
                tracking = self._repo.active_branch.tracking_branch()
                if tracking:
                    ahead = len(list(self._repo.iter_commits(f"{tracking}..HEAD")))
                    behind = len(list(self._repo.iter_commits(f"HEAD..{tracking}")))
                    status.ahead = ahead
                    status.behind = behind
            except Exception:
                pass

            return status
        except Exception:
            return GitStatus()

    def get_diff(self, file_path: Optional[str] = None) -> str:
        """Get the diff for changes."""
        if not self.is_available:
            return ""

        try:
            if file_path:
                return self._repo.git.diff(file_path)
            return self._repo.git.diff()
        except Exception:
            return ""

    def get_staged_diff(self) -> str:
        """Get the diff for staged changes."""
        if not self.is_available:
            return ""

        try:
            return self._repo.git.diff("--cached")
        except Exception:
            return ""

    def get_recent_commits(self, limit: int = 10) -> List[GitCommit]:
        """Get recent commits."""
        if not self.is_available:
            return []

        try:
            commits = []
            for commit in self._repo.iter_commits(max_count=limit):
                commits.append(GitCommit(
                    sha=commit.hexsha[:7],
                    message=commit.message.strip().split("\n")[0],
                    author=commit.author.name,
                    date=datetime.fromtimestamp(commit.committed_date),
                ))
            return commits
        except Exception:
            return []

    def get_file_history(self, file_path: str, limit: int = 10) -> List[GitCommit]:
        """Get commit history for a file."""
        if not self.is_available:
            return []

        try:
            commits = []
            for commit in self._repo.iter_commits(paths=file_path, max_count=limit):
                commits.append(GitCommit(
                    sha=commit.hexsha[:7],
                    message=commit.message.strip().split("\n")[0],
                    author=commit.author.name,
                    date=datetime.fromtimestamp(commit.committed_date),
                ))
            return commits
        except Exception:
            return []

    def stage_file(self, file_path: str) -> bool:
        """Stage a file."""
        if not self.is_available:
            return False

        try:
            self._repo.index.add([file_path])
            return True
        except Exception:
            return False

    def stage_all(self) -> bool:
        """Stage all changes."""
        if not self.is_available:
            return False

        try:
            self._repo.git.add("-A")
            return True
        except Exception:
            return False

    def commit(self, message: str) -> Tuple[bool, str]:
        """Create a commit."""
        if not self.is_available:
            return False, "Git not available"

        try:
            commit = self._repo.index.commit(message)
            return True, commit.hexsha[:7]
        except Exception as e:
            return False, str(e)

    def get_branch_list(self) -> List[str]:
        """Get list of branches."""
        if not self.is_available:
            return []

        try:
            return [b.name for b in self._repo.branches]
        except Exception:
            return []

    def get_status_summary(self) -> str:
        """Get a formatted status summary."""
        status = self.get_status()

        if not status.is_repo:
            return "📁 Not a git repository"

        lines = [f"🌿 Branch: {status.branch}"]

        if status.ahead > 0:
            lines.append(f"   ↑ {status.ahead} ahead")
        if status.behind > 0:
            lines.append(f"   ↓ {status.behind} behind")

        if status.staged:
            lines.append(f"✅ Staged: {len(status.staged)} files")
        if status.modified:
            lines.append(f"📝 Modified: {len(status.modified)} files")
        if status.untracked:
            lines.append(f"❓ Untracked: {len(status.untracked)} files")

        if not status.has_changes:
            lines.append("✨ Working tree clean")

        return "\n".join(lines)
