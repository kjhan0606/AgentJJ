"""OpenAI planning provider."""

from typing import AsyncIterator, List

from .base import BasePlanningProvider, ProviderConfig, ProviderType, PLANNING_SYSTEM_PROMPT
from ...models.goal import ProjectGoal


class OpenAIPlanningProvider(BasePlanningProvider):
    """Planning provider using OpenAI."""

    provider_type = ProviderType.OPENAI

    def __init__(self, config: ProviderConfig):
        """Initialize OpenAI provider."""
        super().__init__(config)
        if not config.api_key:
            raise ValueError("OpenAI API key is required")

        try:
            from openai import AsyncOpenAI
        except ImportError:
            raise ImportError("openai package is required. Install with: pip install openai")

        self.client = AsyncOpenAI(api_key=config.api_key)
        self.model_id = config.model_id or self.get_default_model()

    async def generate_plan_stream(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Generate plan using OpenAI with streaming."""
        prompt = self._build_goal_prompt(goal, context)

        # Reset and store new conversation
        self._history = [
            {"role": "system", "content": PLANNING_SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]

        full_response = ""
        stream = await self.client.chat.completions.create(
            model=self.model_id,
            messages=self._history,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                text = chunk.choices[0].delta.content
                full_response += text
                yield text

        # Store response in history
        self._history.append({"role": "assistant", "content": full_response})

    async def refine_plan_stream(
        self,
        feedback: str
    ) -> AsyncIterator[str]:
        """Refine plan using OpenAI with streaming."""
        if not self._history:
            yield "Error: No previous plan to refine"
            return

        refinement_prompt = self._build_refinement_prompt(feedback)
        self._history.append({"role": "user", "content": refinement_prompt})

        full_response = ""
        stream = await self.client.chat.completions.create(
            model=self.model_id,
            messages=self._history,
            stream=True,
        )

        async for chunk in stream:
            if chunk.choices[0].delta.content:
                text = chunk.choices[0].delta.content
                full_response += text
                yield text

        self._history.append({"role": "assistant", "content": full_response})

    @classmethod
    def get_default_model(cls) -> str:
        """Get default OpenAI model."""
        return "gpt-4o-mini"

    @classmethod
    def get_available_models(cls) -> List[str]:
        """Get available OpenAI models."""
        return [
            "gpt-4o",
            "gpt-4o-mini",
            "gpt-4-turbo",
            "gpt-3.5-turbo",
        ]
