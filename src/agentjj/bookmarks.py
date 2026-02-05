"""Bookmark system for saving important conversations."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional


@dataclass
class Bookmark:
    """A bookmarked conversation."""
    id: str
    title: str
    instruction: str
    output: str
    tags: List[str] = field(default_factory=list)
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "title": self.title,
            "instruction": self.instruction,
            "output": self.output,
            "tags": self.tags,
            "notes": self.notes,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Bookmark":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            title=data["title"],
            instruction=data["instruction"],
            output=data["output"],
            tags=data.get("tags", []),
            notes=data.get("notes", ""),
            created_at=datetime.fromisoformat(data["created_at"]),
        )


class BookmarkManager:
    """Manager for bookmarks."""

    def __init__(self, data_dir: Path):
        """Initialize the bookmark manager."""
        self.data_dir = data_dir
        self.bookmarks_file = data_dir / "bookmarks.json"
        self.bookmarks: List[Bookmark] = []
        self._load_bookmarks()

    def _load_bookmarks(self) -> None:
        """Load bookmarks from file."""
        if self.bookmarks_file.exists():
            try:
                with open(self.bookmarks_file, "r") as f:
                    data = json.load(f)
                self.bookmarks = [Bookmark.from_dict(b) for b in data]
            except Exception:
                self.bookmarks = []

    def save(self) -> None:
        """Save bookmarks to file."""
        with open(self.bookmarks_file, "w") as f:
            json.dump([b.to_dict() for b in self.bookmarks], f, indent=2, ensure_ascii=False)

    def add(self, title: str, instruction: str, output: str, tags: List[str] = None) -> Bookmark:
        """Add a new bookmark."""
        import uuid
        bookmark = Bookmark(
            id=str(uuid.uuid4())[:8],
            title=title,
            instruction=instruction,
            output=output,
            tags=tags or [],
        )
        self.bookmarks.append(bookmark)
        self.save()
        return bookmark

    def delete(self, bookmark_id: str) -> bool:
        """Delete a bookmark."""
        for i, b in enumerate(self.bookmarks):
            if b.id == bookmark_id:
                del self.bookmarks[i]
                self.save()
                return True
        return False

    def get(self, bookmark_id: str) -> Optional[Bookmark]:
        """Get a bookmark by ID."""
        for b in self.bookmarks:
            if b.id == bookmark_id:
                return b
        return None

    def get_all(self) -> List[Bookmark]:
        """Get all bookmarks."""
        return self.bookmarks.copy()

    def search(self, query: str) -> List[Bookmark]:
        """Search bookmarks."""
        query = query.lower()
        return [
            b for b in self.bookmarks
            if query in b.title.lower()
            or query in b.instruction.lower()
            or query in b.notes.lower()
            or any(query in tag.lower() for tag in b.tags)
        ]

    def get_by_tag(self, tag: str) -> List[Bookmark]:
        """Get bookmarks by tag."""
        tag = tag.lower()
        return [b for b in self.bookmarks if any(t.lower() == tag for t in b.tags)]

    def get_all_tags(self) -> List[str]:
        """Get all unique tags."""
        tags = set()
        for b in self.bookmarks:
            tags.update(b.tags)
        return sorted(tags)

    def update_notes(self, bookmark_id: str, notes: str) -> bool:
        """Update bookmark notes."""
        for b in self.bookmarks:
            if b.id == bookmark_id:
                b.notes = notes
                self.save()
                return True
        return False

    def add_tag(self, bookmark_id: str, tag: str) -> bool:
        """Add a tag to a bookmark."""
        for b in self.bookmarks:
            if b.id == bookmark_id:
                if tag not in b.tags:
                    b.tags.append(tag)
                    self.save()
                return True
        return False
