"""Configuration management for AgentJJ."""

import os
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import List, Optional


class PlanningProvider(Enum):
    """Available AI providers for planning."""
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"

    @classmethod
    def choices(cls) -> List[tuple]:
        """Get choices for UI select."""
        return [
            (cls.GEMINI.value, "🔷 Google Gemini"),
            (cls.OPENAI.value, "🟢 OpenAI (GPT-4o)"),
            (cls.ANTHROPIC.value, "🟠 Anthropic Claude"),
            (cls.OLLAMA.value, "🏠 Ollama (Local)"),
        ]


# Default models for each provider
DEFAULT_MODELS = {
    PlanningProvider.GEMINI: "gemini-2.0-flash",
    PlanningProvider.OPENAI: "gpt-4o-mini",
    PlanningProvider.ANTHROPIC: "claude-3-5-sonnet-20241022",
    PlanningProvider.OLLAMA: "llama3.2",
}


class FileRequestMode(Enum):
    """File request mode for Gemini."""
    AUTO = "auto"                    # Gemini requests, system auto-loads
    AUTO_CONFIRM = "auto_confirm"    # Gemini requests, user confirms before loading
    PROJECT_SCAN = "project_scan"    # Always send project structure first
    MANUAL = "manual"                # Manual only (Ctrl+D/F)

    @classmethod
    def choices(cls) -> List[tuple]:
        """Get choices for UI select."""
        return [
            (cls.AUTO.value, "🤖 자동 (Gemini가 요청하면 자동 로드)"),
            (cls.AUTO_CONFIRM.value, "✅ 자동+확인 (로드 전 사용자 확인)"),
            (cls.PROJECT_SCAN.value, "📁 프로젝트 스캔 (항상 전체 구조 전송)"),
            (cls.MANUAL.value, "🔧 수동 (Ctrl+D/F로만 전송)"),
        ]


@dataclass
class Config:
    """Application configuration."""

    # Planning provider configuration
    planning_provider: PlanningProvider = PlanningProvider.GEMINI
    planning_model: Optional[str] = None  # Auto-detect if None
    ollama_base_url: str = "http://localhost:11434"

    # API Keys (loaded from environment)
    gemini_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None

    # Claude execution configuration
    claude_command: str = "claude"
    working_directory: str = field(default_factory=os.getcwd)
    data_dir: Path = field(default_factory=lambda: Path.home() / ".agentjj")
    max_history_length: int = 100
    log_enabled: bool = True
    file_request_mode: FileRequestMode = FileRequestMode.AUTO

    def __post_init__(self):
        """Ensure data directory exists."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "sessions").mkdir(exist_ok=True)
        (self.data_dir / "logs").mkdir(exist_ok=True)

    @property
    def sessions_dir(self) -> Path:
        """Get sessions directory."""
        return self.data_dir / "sessions"

    @property
    def logs_dir(self) -> Path:
        """Get logs directory."""
        return self.data_dir / "logs"

    @classmethod
    def from_env(cls) -> "Config":
        """Load configuration from environment variables."""
        # Get API keys from environment
        gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        openai_key = os.environ.get("OPENAI_API_KEY")
        anthropic_key = os.environ.get("ANTHROPIC_API_KEY")

        # Determine default provider based on available keys
        provider_str = os.environ.get("AGENTJJ_PROVIDER", "").lower()
        if provider_str:
            try:
                provider = PlanningProvider(provider_str)
            except ValueError:
                provider = PlanningProvider.GEMINI
        else:
            # Auto-detect based on available API keys
            if gemini_key:
                provider = PlanningProvider.GEMINI
            elif openai_key:
                provider = PlanningProvider.OPENAI
            elif anthropic_key:
                provider = PlanningProvider.ANTHROPIC
            else:
                provider = PlanningProvider.OLLAMA

        return cls(
            planning_provider=provider,
            planning_model=os.environ.get("AGENTJJ_MODEL"),
            ollama_base_url=os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434"),
            gemini_api_key=gemini_key,
            openai_api_key=openai_key,
            anthropic_api_key=anthropic_key,
            claude_command=os.environ.get("CLAUDE_COMMAND", "claude"),
            working_directory=os.environ.get("AGENTJJ_WORKDIR", os.getcwd()),
        )

    def get_api_key_for_provider(self, provider: PlanningProvider) -> Optional[str]:
        """Get the API key for a specific provider."""
        keys = {
            PlanningProvider.GEMINI: self.gemini_api_key,
            PlanningProvider.OPENAI: self.openai_api_key,
            PlanningProvider.ANTHROPIC: self.anthropic_api_key,
            PlanningProvider.OLLAMA: None,
        }
        return keys.get(provider)

    def get_default_model_for_provider(self, provider: PlanningProvider) -> str:
        """Get the default model for a specific provider."""
        return DEFAULT_MODELS.get(provider, "")

    def is_provider_available(self, provider: PlanningProvider) -> bool:
        """Check if a provider is available (has API key or is Ollama)."""
        if provider == PlanningProvider.OLLAMA:
            return True
        return self.get_api_key_for_provider(provider) is not None

    def get_available_providers(self) -> List[PlanningProvider]:
        """Get list of available providers."""
        return [p for p in PlanningProvider if self.is_provider_available(p)]


def get_config() -> Config:
    """Get the application configuration."""
    return Config.from_env()
