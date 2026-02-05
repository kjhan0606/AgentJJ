"""Project presets for saving project-specific settings."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Any


@dataclass
class ProjectPreset:
    """A project preset with saved settings."""
    id: str
    name: str
    path: str                                    # Project root path
    gemini_model: str = "gemini-2.0-flash"
    file_request_mode: str = "auto"
    default_prompts: List[str] = field(default_factory=list)
    ignore_patterns: List[str] = field(default_factory=list)
    include_patterns: List[str] = field(default_factory=list)
    environment_vars: Dict[str, str] = field(default_factory=dict)
    custom_system_prompt: str = ""
    auto_load_files: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    last_used: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "path": self.path,
            "gemini_model": self.gemini_model,
            "file_request_mode": self.file_request_mode,
            "default_prompts": self.default_prompts,
            "ignore_patterns": self.ignore_patterns,
            "include_patterns": self.include_patterns,
            "environment_vars": self.environment_vars,
            "custom_system_prompt": self.custom_system_prompt,
            "auto_load_files": self.auto_load_files,
            "created_at": self.created_at.isoformat(),
            "last_used": self.last_used.isoformat() if self.last_used else None,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectPreset":
        return cls(
            id=data["id"],
            name=data["name"],
            path=data["path"],
            gemini_model=data.get("gemini_model", "gemini-2.0-flash"),
            file_request_mode=data.get("file_request_mode", "auto"),
            default_prompts=data.get("default_prompts", []),
            ignore_patterns=data.get("ignore_patterns", []),
            include_patterns=data.get("include_patterns", []),
            environment_vars=data.get("environment_vars", {}),
            custom_system_prompt=data.get("custom_system_prompt", ""),
            auto_load_files=data.get("auto_load_files", []),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_used=datetime.fromisoformat(data["last_used"]) if data.get("last_used") else None,
            metadata=data.get("metadata", {}),
        )


# Default ignore patterns
DEFAULT_IGNORE_PATTERNS = [
    "__pycache__",
    "*.pyc",
    ".git",
    "node_modules",
    ".venv",
    "venv",
    ".env",
    "*.log",
    ".DS_Store",
    "dist",
    "build",
    "*.egg-info",
]

# Common project type configurations
PROJECT_TYPE_CONFIGS = {
    "python": {
        "include_patterns": ["*.py", "pyproject.toml", "requirements.txt", "setup.py"],
        "ignore_patterns": DEFAULT_IGNORE_PATTERNS + ["*.egg-info", ".pytest_cache"],
        "auto_load_files": ["pyproject.toml", "README.md"],
    },
    "javascript": {
        "include_patterns": ["*.js", "*.ts", "*.jsx", "*.tsx", "package.json"],
        "ignore_patterns": DEFAULT_IGNORE_PATTERNS + ["node_modules", "dist", "build"],
        "auto_load_files": ["package.json", "README.md"],
    },
    "rust": {
        "include_patterns": ["*.rs", "Cargo.toml"],
        "ignore_patterns": DEFAULT_IGNORE_PATTERNS + ["target"],
        "auto_load_files": ["Cargo.toml", "README.md"],
    },
    "go": {
        "include_patterns": ["*.go", "go.mod", "go.sum"],
        "ignore_patterns": DEFAULT_IGNORE_PATTERNS,
        "auto_load_files": ["go.mod", "README.md"],
    },
}


class PresetManager:
    """Manager for project presets."""

    def __init__(self, data_dir: Path):
        """Initialize the preset manager."""
        self.data_dir = data_dir
        self.presets_file = data_dir / "presets.json"
        self.presets: Dict[str, ProjectPreset] = {}
        self.active_preset: Optional[ProjectPreset] = None
        self._load()

    def _load(self) -> None:
        """Load presets from file."""
        if self.presets_file.exists():
            try:
                with open(self.presets_file, "r") as f:
                    data = json.load(f)
                for item in data:
                    preset = ProjectPreset.from_dict(item)
                    self.presets[preset.id] = preset
            except Exception:
                pass

    def save(self) -> None:
        """Save presets to file."""
        data = [p.to_dict() for p in self.presets.values()]
        with open(self.presets_file, "w") as f:
            json.dump(data, f, indent=2)

    def create_preset(
        self,
        name: str,
        path: str,
        project_type: Optional[str] = None,
        **kwargs
    ) -> ProjectPreset:
        """Create a new preset."""
        import uuid

        preset = ProjectPreset(
            id=uuid.uuid4().hex[:8],
            name=name,
            path=path,
            **kwargs
        )

        # Apply project type config if specified
        if project_type and project_type in PROJECT_TYPE_CONFIGS:
            config = PROJECT_TYPE_CONFIGS[project_type]
            preset.include_patterns = config.get("include_patterns", [])
            preset.ignore_patterns = config.get("ignore_patterns", DEFAULT_IGNORE_PATTERNS)
            preset.auto_load_files = config.get("auto_load_files", [])

        self.presets[preset.id] = preset
        self.save()
        return preset

    def update_preset(self, preset_id: str, **updates) -> Optional[ProjectPreset]:
        """Update a preset."""
        preset = self.presets.get(preset_id)
        if not preset:
            return None

        for key, value in updates.items():
            if hasattr(preset, key):
                setattr(preset, key, value)

        self.save()
        return preset

    def delete_preset(self, preset_id: str) -> bool:
        """Delete a preset."""
        if preset_id in self.presets:
            del self.presets[preset_id]
            if self.active_preset and self.active_preset.id == preset_id:
                self.active_preset = None
            self.save()
            return True
        return False

    def get_preset(self, preset_id: str) -> Optional[ProjectPreset]:
        """Get a preset by ID."""
        return self.presets.get(preset_id)

    def get_preset_for_path(self, path: str) -> Optional[ProjectPreset]:
        """Get preset for a given path."""
        path = str(Path(path).resolve())
        for preset in self.presets.values():
            preset_path = str(Path(preset.path).resolve())
            if path.startswith(preset_path):
                return preset
        return None

    def activate_preset(self, preset_id: str) -> bool:
        """Activate a preset."""
        preset = self.presets.get(preset_id)
        if preset:
            preset.last_used = datetime.now()
            self.active_preset = preset
            self.save()
            return True
        return False

    def deactivate_preset(self) -> None:
        """Deactivate current preset."""
        self.active_preset = None

    def get_all_presets(self) -> List[ProjectPreset]:
        """Get all presets."""
        return list(self.presets.values())

    def get_recent_presets(self, limit: int = 5) -> List[ProjectPreset]:
        """Get recently used presets."""
        used = [p for p in self.presets.values() if p.last_used]
        used.sort(key=lambda p: p.last_used, reverse=True)
        return used[:limit]

    def detect_project_type(self, path: str) -> Optional[str]:
        """Detect project type from files."""
        path = Path(path)

        if (path / "pyproject.toml").exists() or (path / "setup.py").exists():
            return "python"
        elif (path / "package.json").exists():
            return "javascript"
        elif (path / "Cargo.toml").exists():
            return "rust"
        elif (path / "go.mod").exists():
            return "go"

        return None

    def auto_create_preset(self, path: str, name: Optional[str] = None) -> ProjectPreset:
        """Automatically create a preset from path."""
        path = str(Path(path).resolve())
        project_type = self.detect_project_type(path)
        name = name or Path(path).name

        return self.create_preset(
            name=name,
            path=path,
            project_type=project_type
        )


# Global instance
_preset_manager: Optional[PresetManager] = None


def get_preset_manager(data_dir: Optional[Path] = None) -> PresetManager:
    """Get the global preset manager instance."""
    global _preset_manager
    if _preset_manager is None:
        if data_dir is None:
            import os
            data_dir = Path(os.path.expanduser("~/.config/agentjj"))
            data_dir.mkdir(parents=True, exist_ok=True)
        _preset_manager = PresetManager(data_dir)
    return _preset_manager
