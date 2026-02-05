"""Prompt templates system."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


@dataclass
class PromptTemplate:
    """A saved prompt template."""
    id: str
    name: str
    content: str
    category: str = "general"
    usage_count: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    last_used: Optional[datetime] = None

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "name": self.name,
            "content": self.content,
            "category": self.category,
            "usage_count": self.usage_count,
            "created_at": self.created_at.isoformat(),
            "last_used": self.last_used.isoformat() if self.last_used else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PromptTemplate":
        """Create from dictionary."""
        return cls(
            id=data["id"],
            name=data["name"],
            content=data["content"],
            category=data.get("category", "general"),
            usage_count=data.get("usage_count", 0),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_used=datetime.fromisoformat(data["last_used"]) if data.get("last_used") else None,
        )


# Built-in templates
DEFAULT_TEMPLATES = [
    PromptTemplate(
        id="code_review",
        name="Code Review",
        content="이 파일을 리뷰하고 개선점을 제안해줘: {file}",
        category="review",
    ),
    PromptTemplate(
        id="bug_fix",
        name="Bug Fix",
        content="다음 에러를 수정해줘: {error}",
        category="fix",
    ),
    PromptTemplate(
        id="add_tests",
        name="Add Tests",
        content="{file} 파일에 대한 유닛 테스트를 작성해줘",
        category="testing",
    ),
    PromptTemplate(
        id="refactor",
        name="Refactor",
        content="{file} 파일을 리팩토링해줘. 가독성과 성능을 개선해줘.",
        category="refactor",
    ),
    PromptTemplate(
        id="add_docs",
        name="Add Documentation",
        content="{file} 파일에 docstring과 주석을 추가해줘",
        category="docs",
    ),
    PromptTemplate(
        id="explain",
        name="Explain Code",
        content="{file} 파일의 코드가 어떻게 동작하는지 설명해줘",
        category="explain",
    ),
    PromptTemplate(
        id="optimize",
        name="Optimize",
        content="{file} 파일의 성능을 최적화해줘",
        category="optimize",
    ),
    PromptTemplate(
        id="add_feature",
        name="Add Feature",
        content="{feature} 기능을 추가해줘",
        category="feature",
    ),
    PromptTemplate(
        id="create_file",
        name="Create File",
        content="{description} 기능을 하는 {filename} 파일을 만들어줘",
        category="create",
    ),
    PromptTemplate(
        id="git_commit",
        name="Git Commit",
        content="변경사항을 검토하고 적절한 커밋 메시지와 함께 커밋해줘",
        category="git",
    ),
]


class TemplateManager:
    """Manager for prompt templates."""

    def __init__(self, data_dir: Path):
        """Initialize the template manager."""
        self.data_dir = data_dir
        self.templates_file = data_dir / "templates.json"
        self.templates: Dict[str, PromptTemplate] = {}
        self._load_templates()

    def _load_templates(self) -> None:
        """Load templates from file and add defaults."""
        # Add default templates
        for template in DEFAULT_TEMPLATES:
            self.templates[template.id] = template

        # Load custom templates
        if self.templates_file.exists():
            try:
                with open(self.templates_file, "r") as f:
                    data = json.load(f)
                for item in data:
                    template = PromptTemplate.from_dict(item)
                    self.templates[template.id] = template
            except Exception:
                pass

    def save(self) -> None:
        """Save custom templates to file."""
        # Only save non-default templates
        custom = [
            t.to_dict() for t in self.templates.values()
            if t.id not in [d.id for d in DEFAULT_TEMPLATES]
        ]
        with open(self.templates_file, "w") as f:
            json.dump(custom, f, indent=2)

    def add_template(self, name: str, content: str, category: str = "custom") -> PromptTemplate:
        """Add a new template."""
        import uuid
        template_id = f"custom_{uuid.uuid4().hex[:8]}"
        template = PromptTemplate(
            id=template_id,
            name=name,
            content=content,
            category=category,
        )
        self.templates[template_id] = template
        self.save()
        return template

    def delete_template(self, template_id: str) -> bool:
        """Delete a template."""
        if template_id in self.templates:
            # Don't delete default templates
            if template_id in [d.id for d in DEFAULT_TEMPLATES]:
                return False
            del self.templates[template_id]
            self.save()
            return True
        return False

    def use_template(self, template_id: str, **variables) -> Optional[str]:
        """Use a template and fill in variables."""
        template = self.templates.get(template_id)
        if not template:
            return None

        template.usage_count += 1
        template.last_used = datetime.now()
        self.save()

        content = template.content
        for key, value in variables.items():
            content = content.replace(f"{{{key}}}", str(value))
        return content

    def get_all(self) -> List[PromptTemplate]:
        """Get all templates."""
        return list(self.templates.values())

    def get_by_category(self, category: str) -> List[PromptTemplate]:
        """Get templates by category."""
        return [t for t in self.templates.values() if t.category == category]

    def search(self, query: str) -> List[PromptTemplate]:
        """Search templates by name or content."""
        query = query.lower()
        return [
            t for t in self.templates.values()
            if query in t.name.lower() or query in t.content.lower()
        ]

    def get_recent(self, limit: int = 5) -> List[PromptTemplate]:
        """Get recently used templates."""
        used = [t for t in self.templates.values() if t.last_used]
        used.sort(key=lambda t: t.last_used, reverse=True)
        return used[:limit]

    def get_popular(self, limit: int = 5) -> List[PromptTemplate]:
        """Get most used templates."""
        templates = list(self.templates.values())
        templates.sort(key=lambda t: t.usage_count, reverse=True)
        return templates[:limit]

    def record_usage(self, content: str) -> None:
        """Record usage of a template by its content."""
        for template in self.templates.values():
            if template.content == content:
                template.usage_count += 1
                template.last_used = datetime.now()
                self.save()
                break
