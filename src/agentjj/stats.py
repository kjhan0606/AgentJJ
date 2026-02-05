"""Statistics and achievements system."""

import json
from dataclasses import dataclass, field, asdict
from datetime import datetime, date
from pathlib import Path
from typing import Dict, List, Optional, Set


@dataclass
class Achievement:
    """An achievement/badge."""
    id: str
    name: str
    description: str
    icon: str
    unlocked: bool = False
    unlocked_at: Optional[datetime] = None


# Achievement definitions
ACHIEVEMENTS = {
    "first_run": Achievement(
        id="first_run",
        name="Hello World",
        description="Run your first instruction",
        icon="🎉",
    ),
    "ten_runs": Achievement(
        id="ten_runs",
        name="Getting Started",
        description="Run 10 instructions",
        icon="🚀",
    ),
    "fifty_runs": Achievement(
        id="fifty_runs",
        name="Power User",
        description="Run 50 instructions",
        icon="💪",
    ),
    "hundred_runs": Achievement(
        id="hundred_runs",
        name="Centurion",
        description="Run 100 instructions",
        icon="🏆",
    ),
    "five_hundred_runs": Achievement(
        id="five_hundred_runs",
        name="Legendary",
        description="Run 500 instructions",
        icon="👑",
    ),
    "perfect_streak": Achievement(
        id="perfect_streak",
        name="Flawless",
        description="10 successful runs in a row",
        icon="✨",
    ),
    "night_owl": Achievement(
        id="night_owl",
        name="Night Owl",
        description="Use AgentJJ after midnight",
        icon="🦉",
    ),
    "early_bird": Achievement(
        id="early_bird",
        name="Early Bird",
        description="Use AgentJJ before 6 AM",
        icon="🐦",
    ),
    "marathon": Achievement(
        id="marathon",
        name="Marathon",
        description="Single session over 2 hours",
        icon="🏃",
    ),
    "editor": Achievement(
        id="editor",
        name="Perfectionist",
        description="Edit an instruction before running",
        icon="✏️",
    ),
    "bookworm": Achievement(
        id="bookworm",
        name="Bookworm",
        description="Create 10 bookmarks",
        icon="📚",
    ),
    "explorer": Achievement(
        id="explorer",
        name="Explorer",
        description="Use file browser 20 times",
        icon="🗺️",
    ),
    "stylist": Achievement(
        id="stylist",
        name="Stylist",
        description="Try 5 different themes",
        icon="🎨",
    ),
    "multitasker": Achievement(
        id="multitasker",
        name="Multitasker",
        description="Create 10 sessions",
        icon="📂",
    ),
    "konami": Achievement(
        id="konami",
        name="Secret Found",
        description="Discover the Konami code",
        icon="🎮",
    ),
}


@dataclass
class Stats:
    """User statistics."""
    total_runs: int = 0
    successful_runs: int = 0
    failed_runs: int = 0
    total_sessions: int = 0
    total_edits: int = 0
    total_bookmarks: int = 0
    total_file_browses: int = 0
    themes_used: Set[str] = field(default_factory=set)
    current_streak: int = 0
    best_streak: int = 0
    total_tokens_used: int = 0
    first_use: Optional[datetime] = None
    last_use: Optional[datetime] = None
    session_start: Optional[datetime] = None
    unlocked_achievements: Set[str] = field(default_factory=set)
    daily_runs: Dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "total_runs": self.total_runs,
            "successful_runs": self.successful_runs,
            "failed_runs": self.failed_runs,
            "total_sessions": self.total_sessions,
            "total_edits": self.total_edits,
            "total_bookmarks": self.total_bookmarks,
            "total_file_browses": self.total_file_browses,
            "themes_used": list(self.themes_used),
            "current_streak": self.current_streak,
            "best_streak": self.best_streak,
            "total_tokens_used": self.total_tokens_used,
            "first_use": self.first_use.isoformat() if self.first_use else None,
            "last_use": self.last_use.isoformat() if self.last_use else None,
            "unlocked_achievements": list(self.unlocked_achievements),
            "daily_runs": self.daily_runs,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Stats":
        """Create from dictionary."""
        stats = cls()
        stats.total_runs = data.get("total_runs", 0)
        stats.successful_runs = data.get("successful_runs", 0)
        stats.failed_runs = data.get("failed_runs", 0)
        stats.total_sessions = data.get("total_sessions", 0)
        stats.total_edits = data.get("total_edits", 0)
        stats.total_bookmarks = data.get("total_bookmarks", 0)
        stats.total_file_browses = data.get("total_file_browses", 0)
        stats.themes_used = set(data.get("themes_used", []))
        stats.current_streak = data.get("current_streak", 0)
        stats.best_streak = data.get("best_streak", 0)
        stats.total_tokens_used = data.get("total_tokens_used", 0)
        if data.get("first_use"):
            stats.first_use = datetime.fromisoformat(data["first_use"])
        if data.get("last_use"):
            stats.last_use = datetime.fromisoformat(data["last_use"])
        stats.unlocked_achievements = set(data.get("unlocked_achievements", []))
        stats.daily_runs = data.get("daily_runs", {})
        return stats


class StatsManager:
    """Manager for user statistics and achievements."""

    def __init__(self, data_dir: Path):
        """Initialize the stats manager."""
        self.data_dir = data_dir
        self.stats_file = data_dir / "stats.json"
        self.stats = self._load_stats()
        self._pending_achievements: List[Achievement] = []

    def _load_stats(self) -> Stats:
        """Load stats from file."""
        if self.stats_file.exists():
            try:
                with open(self.stats_file, "r") as f:
                    data = json.load(f)
                return Stats.from_dict(data)
            except Exception:
                pass
        return Stats()

    def save(self) -> None:
        """Save stats to file."""
        with open(self.stats_file, "w") as f:
            json.dump(self.stats.to_dict(), f, indent=2)

    def record_run(self, success: bool = True, edited: bool = False) -> List[Achievement]:
        """Record a run and check for achievements."""
        now = datetime.now()
        today = date.today().isoformat()

        # Update stats
        self.stats.total_runs += 1
        self.stats.daily_runs[today] = self.stats.daily_runs.get(today, 0) + 1

        if success:
            self.stats.successful_runs += 1
            self.stats.current_streak += 1
            if self.stats.current_streak > self.stats.best_streak:
                self.stats.best_streak = self.stats.current_streak
        else:
            self.stats.failed_runs += 1
            self.stats.current_streak = 0

        if edited:
            self.stats.total_edits += 1

        if self.stats.first_use is None:
            self.stats.first_use = now
        self.stats.last_use = now

        # Check achievements
        new_achievements = []

        if self.stats.total_runs == 1:
            new_achievements.extend(self._unlock("first_run"))
        if self.stats.total_runs == 10:
            new_achievements.extend(self._unlock("ten_runs"))
        if self.stats.total_runs == 50:
            new_achievements.extend(self._unlock("fifty_runs"))
        if self.stats.total_runs == 100:
            new_achievements.extend(self._unlock("hundred_runs"))
        if self.stats.total_runs == 500:
            new_achievements.extend(self._unlock("five_hundred_runs"))
        if self.stats.current_streak == 10:
            new_achievements.extend(self._unlock("perfect_streak"))
        if edited and "editor" not in self.stats.unlocked_achievements:
            new_achievements.extend(self._unlock("editor"))

        # Time-based achievements
        hour = now.hour
        if hour >= 0 and hour < 5:
            new_achievements.extend(self._unlock("night_owl"))
        if hour >= 5 and hour < 6:
            new_achievements.extend(self._unlock("early_bird"))

        self.save()
        return new_achievements

    def record_execution(self, success: bool = True) -> List[Achievement]:
        """Record an execution result (alias for record_run)."""
        return self.record_run(success=success)

    def record_session_start(self) -> List[Achievement]:
        """Record start of a new session (alias for record_session)."""
        return self.record_session()

    def record_session(self) -> List[Achievement]:
        """Record a new session."""
        self.stats.total_sessions += 1
        self.stats.session_start = datetime.now()

        new_achievements = []
        if self.stats.total_sessions == 10:
            new_achievements.extend(self._unlock("multitasker"))

        self.save()
        return new_achievements

    def record_bookmark(self) -> List[Achievement]:
        """Record a bookmark."""
        self.stats.total_bookmarks += 1

        new_achievements = []
        if self.stats.total_bookmarks == 10:
            new_achievements.extend(self._unlock("bookworm"))

        self.save()
        return new_achievements

    def record_file_browse(self) -> List[Achievement]:
        """Record a file browse."""
        self.stats.total_file_browses += 1

        new_achievements = []
        if self.stats.total_file_browses == 20:
            new_achievements.extend(self._unlock("explorer"))

        self.save()
        return new_achievements

    def record_theme_change(self, theme: str) -> List[Achievement]:
        """Record a theme change."""
        self.stats.themes_used.add(theme)

        new_achievements = []
        if len(self.stats.themes_used) == 5:
            new_achievements.extend(self._unlock("stylist"))

        self.save()
        return new_achievements

    def check_marathon(self) -> List[Achievement]:
        """Check for marathon achievement."""
        if self.stats.session_start:
            duration = datetime.now() - self.stats.session_start
            if duration.total_seconds() >= 7200:  # 2 hours
                return self._unlock("marathon")
        return []

    def unlock_konami(self) -> List[Achievement]:
        """Unlock konami achievement."""
        return self._unlock("konami")

    def _unlock(self, achievement_id: str) -> List[Achievement]:
        """Unlock an achievement."""
        if achievement_id in self.stats.unlocked_achievements:
            return []

        self.stats.unlocked_achievements.add(achievement_id)
        achievement = ACHIEVEMENTS.get(achievement_id)
        if achievement:
            achievement.unlocked = True
            achievement.unlocked_at = datetime.now()
            return [achievement]
        return []

    def get_achievements(self) -> List[Achievement]:
        """Get all achievements with unlock status."""
        result = []
        for aid, achievement in ACHIEVEMENTS.items():
            a = Achievement(
                id=achievement.id,
                name=achievement.name,
                description=achievement.description,
                icon=achievement.icon,
                unlocked=aid in self.stats.unlocked_achievements,
            )
            result.append(a)
        return result

    @property
    def success_rate(self) -> float:
        """Get success rate."""
        if self.stats.total_runs == 0:
            return 0.0
        return (self.stats.successful_runs / self.stats.total_runs) * 100

    def get_stats_summary(self) -> str:
        """Get a formatted stats summary."""
        unlocked = len(self.stats.unlocked_achievements)
        total = len(ACHIEVEMENTS)

        return f"""
╭─────────────────────────────────────────────╮
│            📊 Statistics Dashboard          │
╰─────────────────────────────────────────────╯

  Total Runs:      {self.stats.total_runs:>6}
  Successful:      {self.stats.successful_runs:>6}  ({self.success_rate:.1f}%)
  Failed:          {self.stats.failed_runs:>6}

  Current Streak:  {self.stats.current_streak:>6} 🔥
  Best Streak:     {self.stats.best_streak:>6} ⭐

  Sessions:        {self.stats.total_sessions:>6}
  Edits:           {self.stats.total_edits:>6}
  Bookmarks:       {self.stats.total_bookmarks:>6}

  Achievements:    {unlocked:>3}/{total} 🏆

  First Use:       {self.stats.first_use.strftime('%Y-%m-%d') if self.stats.first_use else 'Never'}
  Last Use:        {self.stats.last_use.strftime('%Y-%m-%d %H:%M') if self.stats.last_use else 'Never'}
"""
