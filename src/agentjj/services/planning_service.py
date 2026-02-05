"""Planning service - Creates execution plans from goals using various AI providers."""

import json
import re
from typing import Optional, AsyncIterator

from .providers import (
    BasePlanningProvider,
    ProviderType,
    create_provider,
    get_available_providers,
    get_default_provider,
)
from .providers.factory import get_api_key_from_env
from ..models.goal import (
    ProjectGoal, ExecutionPlan, Phase, ExecutionStep,
)


class PlanningService:
    """Service for creating execution plans using AI providers."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_id: Optional[str] = None,
        provider_type: Optional[ProviderType] = None,
        base_url: Optional[str] = None,
    ):
        """Initialize the planning service.

        Args:
            api_key: API key (optional, will try to get from env)
            model_id: Model ID to use (optional)
            provider_type: Which AI provider to use (optional, auto-detect if not provided)
            base_url: Base URL for the API (mainly for Ollama)
        """
        # Auto-detect provider if not specified
        if provider_type is None:
            provider_type = get_default_provider()

        self._provider_type = provider_type
        self._api_key = api_key
        self._model_id = model_id
        self._base_url = base_url

        # Create the provider
        self._provider = self._create_provider()

    def _create_provider(self) -> BasePlanningProvider:
        """Create a provider instance."""
        return create_provider(
            provider_type=self._provider_type,
            api_key=self._api_key,
            model_id=self._model_id,
            base_url=self._base_url,
        )

    @property
    def provider_type(self) -> ProviderType:
        """Get the current provider type."""
        return self._provider_type

    @property
    def provider_name(self) -> str:
        """Get the display name of the current provider."""
        return self._provider.config.display_name

    @property
    def model_id(self) -> str:
        """Get the current model ID."""
        return self._provider.model_id

    def switch_provider(
        self,
        provider_type: ProviderType,
        api_key: Optional[str] = None,
        model_id: Optional[str] = None,
        base_url: Optional[str] = None,
    ) -> None:
        """Switch to a different AI provider.

        Args:
            provider_type: The new provider type
            api_key: API key for the new provider
            model_id: Model ID to use
            base_url: Base URL for the API
        """
        self._provider_type = provider_type
        self._api_key = api_key
        self._model_id = model_id
        self._base_url = base_url
        self._provider = self._create_provider()

    def reset(self) -> None:
        """Reset planning history."""
        self._provider.reset()

    async def create_plan(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> Optional[ExecutionPlan]:
        """Create an execution plan for a goal (non-streaming).

        Args:
            goal: The project goal to plan for
            context: Additional context (file structure, etc.)

        Returns:
            ExecutionPlan or None if planning failed
        """
        full_response = ""
        async for chunk in self.create_plan_stream(goal, context):
            full_response += chunk

        return self._parse_plan(full_response)

    async def create_plan_stream(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Create an execution plan with streaming output.

        Yields text chunks as they're generated.
        """
        async for chunk in self._provider.generate_plan_stream(goal, context):
            yield chunk

    async def refine_plan(
        self,
        feedback: str
    ) -> Optional[ExecutionPlan]:
        """Refine the current plan based on feedback (non-streaming).

        Args:
            feedback: User feedback for plan refinement

        Returns:
            Refined ExecutionPlan or None
        """
        full_response = ""
        async for chunk in self.refine_plan_stream(feedback):
            full_response += chunk

        return self._parse_plan(full_response)

    async def refine_plan_stream(
        self,
        feedback: str
    ) -> AsyncIterator[str]:
        """Refine the current plan with streaming output.

        Yields text chunks as they're generated.
        """
        async for chunk in self._provider.refine_plan_stream(feedback):
            yield chunk

    def _parse_plan(self, text: str) -> Optional[ExecutionPlan]:
        """Parse plan JSON from response text."""
        # Try to extract JSON from the response
        json_match = re.search(r'```json\s*(\{[\s\S]*?\})\s*```', text)
        if json_match:
            json_str = json_match.group(1)
        else:
            # Try to find raw JSON
            json_match = re.search(r'\{[\s\S]*"phases"[\s\S]*\}', text)
            if json_match:
                json_str = json_match.group(0)
            else:
                return None

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError:
            return None

        # Build ExecutionPlan from parsed data
        phases = []
        for i, phase_data in enumerate(data.get("phases", [])):
            steps = []
            for step_data in phase_data.get("steps", []):
                step = ExecutionStep(
                    name=step_data.get("name", ""),
                    description=step_data.get("description", ""),
                    instruction=step_data.get("instruction", ""),
                    requires_approval=step_data.get("requires_approval", True),
                )
                steps.append(step)

            phase = Phase(
                name=phase_data.get("name", f"Phase {i+1}"),
                description=phase_data.get("description", ""),
                objective=phase_data.get("objective", ""),
                steps=steps,
                order=i,
            )
            phases.append(phase)

        plan = ExecutionPlan(
            phases=phases,
            summary=data.get("summary", ""),
            estimated_steps=sum(len(p.steps) for p in phases),
        )

        return plan

    @staticmethod
    def get_available_providers():
        """Get list of available providers."""
        return get_available_providers()
