"""Ollama local planning provider."""

import json
from typing import AsyncIterator, List

import httpx

from .base import BasePlanningProvider, ProviderConfig, ProviderType, PLANNING_SYSTEM_PROMPT
from ...models.goal import ProjectGoal


class OllamaPlanningProvider(BasePlanningProvider):
    """Planning provider using Ollama (local models)."""

    provider_type = ProviderType.OLLAMA

    def __init__(self, config: ProviderConfig):
        """Initialize Ollama provider."""
        super().__init__(config)
        self.base_url = config.base_url or "http://localhost:11434"
        self.model_id = config.model_id or self.get_default_model()

    async def generate_plan_stream(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Generate plan using Ollama with streaming."""
        prompt = self._build_goal_prompt(goal, context)

        # Reset and store new conversation
        self._history = [
            {"role": "system", "content": PLANNING_SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ]

        full_response = ""
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model_id,
                    "messages": self._history,
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            if "message" in data and "content" in data["message"]:
                                text = data["message"]["content"]
                                full_response += text
                                yield text
                        except json.JSONDecodeError:
                            continue

        # Store response in history
        self._history.append({"role": "assistant", "content": full_response})

    async def refine_plan_stream(
        self,
        feedback: str
    ) -> AsyncIterator[str]:
        """Refine plan using Ollama with streaming."""
        if not self._history:
            yield "Error: No previous plan to refine"
            return

        refinement_prompt = self._build_refinement_prompt(feedback)
        self._history.append({"role": "user", "content": refinement_prompt})

        full_response = ""
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json={
                    "model": self.model_id,
                    "messages": self._history,
                    "stream": True,
                },
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if line:
                        try:
                            data = json.loads(line)
                            if "message" in data and "content" in data["message"]:
                                text = data["message"]["content"]
                                full_response += text
                                yield text
                        except json.JSONDecodeError:
                            continue

        self._history.append({"role": "assistant", "content": full_response})

    @classmethod
    def get_default_model(cls) -> str:
        """Get default Ollama model."""
        return "llama3.2"

    @classmethod
    def get_available_models(cls) -> List[str]:
        """Get commonly available Ollama models."""
        return [
            "llama3.2",
            "llama3.1",
            "mistral",
            "codellama",
            "deepseek-coder",
            "qwen2.5-coder",
        ]

    async def list_local_models(self) -> List[str]:
        """List models available on the local Ollama instance."""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
        except Exception:
            return []
