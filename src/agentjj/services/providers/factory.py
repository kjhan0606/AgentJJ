"""Factory for creating planning providers."""

import os
from typing import Optional, List, Dict, Any

from .base import BasePlanningProvider, ProviderConfig, ProviderType
from .gemini import GeminiPlanningProvider
from .openai import OpenAIPlanningProvider
from .anthropic import AnthropicPlanningProvider
from .ollama import OllamaPlanningProvider


# Provider class mapping
PROVIDER_CLASSES = {
    ProviderType.GEMINI: GeminiPlanningProvider,
    ProviderType.OPENAI: OpenAIPlanningProvider,
    ProviderType.ANTHROPIC: AnthropicPlanningProvider,
    ProviderType.OLLAMA: OllamaPlanningProvider,
}

# Environment variable names for API keys
API_KEY_ENV_VARS = {
    ProviderType.GEMINI: ["GEMINI_API_KEY", "GOOGLE_API_KEY"],
    ProviderType.OPENAI: ["OPENAI_API_KEY"],
    ProviderType.ANTHROPIC: ["ANTHROPIC_API_KEY"],
    ProviderType.OLLAMA: [],  # No API key needed
}


def get_api_key_from_env(provider_type: ProviderType) -> Optional[str]:
    """Get API key from environment variables."""
    env_vars = API_KEY_ENV_VARS.get(provider_type, [])
    for var in env_vars:
        key = os.environ.get(var)
        if key:
            return key
    return None


def create_provider(
    provider_type: ProviderType,
    api_key: Optional[str] = None,
    model_id: Optional[str] = None,
    base_url: Optional[str] = None,
) -> BasePlanningProvider:
    """Create a planning provider instance.

    Args:
        provider_type: The type of provider to create
        api_key: API key (optional, will try to get from env if not provided)
        model_id: Model ID to use (optional, will use default if not provided)
        base_url: Base URL for the API (mainly for Ollama)

    Returns:
        A planning provider instance

    Raises:
        ValueError: If provider type is invalid or API key is missing
    """
    if provider_type not in PROVIDER_CLASSES:
        raise ValueError(f"Unknown provider type: {provider_type}")

    # Get API key from environment if not provided
    if api_key is None:
        api_key = get_api_key_from_env(provider_type)

    # Ollama doesn't need an API key
    if provider_type != ProviderType.OLLAMA and not api_key:
        raise ValueError(
            f"API key is required for {provider_type.value}. "
            f"Set one of: {', '.join(API_KEY_ENV_VARS.get(provider_type, []))}"
        )

    config = ProviderConfig(
        provider_type=provider_type,
        api_key=api_key,
        model_id=model_id,
        base_url=base_url,
    )

    provider_class = PROVIDER_CLASSES[provider_type]
    return provider_class(config)


def get_available_providers() -> List[Dict[str, Any]]:
    """Get list of available providers with their status.

    Returns:
        List of provider info dicts with:
        - type: ProviderType
        - name: Display name
        - available: Whether API key is available
        - models: List of available models
    """
    providers = []

    for provider_type, provider_class in PROVIDER_CLASSES.items():
        api_key = get_api_key_from_env(provider_type)
        is_available = api_key is not None or provider_type == ProviderType.OLLAMA

        providers.append({
            "type": provider_type,
            "name": ProviderConfig(provider_type=provider_type).display_name,
            "available": is_available,
            "models": provider_class.get_available_models(),
            "default_model": provider_class.get_default_model(),
        })

    return providers


def get_default_provider() -> ProviderType:
    """Get the default provider based on available API keys.

    Priority:
    1. Gemini (if API key available)
    2. OpenAI (if API key available)
    3. Anthropic (if API key available)
    4. Ollama (always available)
    """
    priority = [
        ProviderType.GEMINI,
        ProviderType.OPENAI,
        ProviderType.ANTHROPIC,
        ProviderType.OLLAMA,
    ]

    for provider_type in priority:
        if provider_type == ProviderType.OLLAMA:
            return provider_type
        if get_api_key_from_env(provider_type):
            return provider_type

    return ProviderType.OLLAMA
