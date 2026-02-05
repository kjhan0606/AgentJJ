"""Anthropic Claude planning provider."""

from typing import AsyncIterator, List

from .base import BasePlanningProvider, ProviderConfig, ProviderType, PLANNING_SYSTEM_PROMPT
from ...models.goal import ProjectGoal


class AnthropicPlanningProvider(BasePlanningProvider):
    """Planning provider using Anthropic Claude."""

    provider_type = ProviderType.ANTHROPIC

    def __init__(self, config: ProviderConfig):
        """Initialize Anthropic provider."""
        super().__init__(config)
        if not config.api_key:
            raise ValueError("Anthropic API key is required")

        try:
            from anthropic import AsyncAnthropic
        except ImportError:
            raise ImportError("anthropic package is required. Install with: pip install anthropic")

        self.client = AsyncAnthropic(api_key=config.api_key)
        self.model_id = config.model_id or self.get_default_model()

    async def generate_plan_stream(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Generate plan using Anthropic with streaming."""
        prompt = self._build_goal_prompt(goal, context)

        # Reset and store new conversation
        self._history = [
            {"role": "user", "content": prompt}
        ]

        full_response = ""
        async with self.client.messages.stream(
            model=self.model_id,
            max_tokens=4096,
            system=PLANNING_SYSTEM_PROMPT,
            messages=self._history,
        ) as stream:
            async for text in stream.text_stream:
                full_response += text
                yield text

        # Store response in history
        self._history.append({"role": "assistant", "content": full_response})

    async def refine_plan_stream(
        self,
        feedback: str
    ) -> AsyncIterator[str]:
        """Refine plan using Anthropic with streaming."""
        if not self._history:
            yield "Error: No previous plan to refine"
            return

        refinement_prompt = self._build_refinement_prompt(feedback)
        self._history.append({"role": "user", "content": refinement_prompt})

        full_response = ""
        async with self.client.messages.stream(
            model=self.model_id,
            max_tokens=4096,
            system=PLANNING_SYSTEM_PROMPT,
            messages=self._history,
        ) as stream:
            async for text in stream.text_stream:
                full_response += text
                yield text

        self._history.append({"role": "assistant", "content": full_response})

    @classmethod
    def get_default_model(cls) -> str:
        """Get default Anthropic model."""
        return "claude-sonnet-4-5-20250929"

    @classmethod
    def get_available_models(cls) -> List[str]:
        """Get available Anthropic models."""
        return [
            "claude-sonnet-4-5-20250929",
            "claude-haiku-4-5-20251001",
            "claude-opus-4-5-20251101",
        ]
