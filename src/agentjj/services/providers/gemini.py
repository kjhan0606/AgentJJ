"""Gemini planning provider with advanced features."""

import base64
import mimetypes
from pathlib import Path
from typing import AsyncIterator, List, Optional

from google import genai
from google.genai import types

from .base import BasePlanningProvider, ProviderConfig, ProviderType, PLANNING_SYSTEM_PROMPT
from ...models.goal import ProjectGoal


class GeminiPlanningProvider(BasePlanningProvider):
    """Planning provider using Google Gemini with advanced features."""

    provider_type = ProviderType.GEMINI

    def __init__(self, config: ProviderConfig):
        """Initialize Gemini provider."""
        super().__init__(config)
        if not config.api_key:
            raise ValueError("Gemini API key is required")
        self.client = genai.Client(api_key=config.api_key)
        self.model_id = config.model_id or self.get_default_model()

        # Feature flags
        self.enable_code_execution = False
        self.enable_google_search = False
        self.attached_files: List[Path] = []

    def set_code_execution(self, enabled: bool):
        """Enable/disable code execution."""
        self.enable_code_execution = enabled

    def set_google_search(self, enabled: bool):
        """Enable/disable Google Search grounding."""
        self.enable_google_search = enabled

    def attach_file(self, file_path: str):
        """Attach a file to the next request."""
        path = Path(file_path)
        if path.exists():
            self.attached_files.append(path)

    def clear_attachments(self):
        """Clear all attached files."""
        self.attached_files.clear()

    def _create_file_part(self, file_path: Path) -> types.Part:
        """Create a Part from a file."""
        mime_type, _ = mimetypes.guess_type(str(file_path))
        if mime_type is None:
            mime_type = "application/octet-stream"

        with open(file_path, "rb") as f:
            data = f.read()

        # For images
        if mime_type.startswith("image/"):
            return types.Part.from_bytes(data=data, mime_type=mime_type)

        # For text files
        if mime_type.startswith("text/") or file_path.suffix in [".py", ".js", ".ts", ".json", ".yaml", ".yml", ".md", ".txt", ".csv"]:
            text_content = data.decode("utf-8", errors="replace")
            return types.Part(text=f"File: {file_path.name}\n```\n{text_content}\n```")

        # For PDFs and other documents
        return types.Part.from_bytes(data=data, mime_type=mime_type)

    def _build_tools(self) -> Optional[List]:
        """Build tools list based on enabled features."""
        tools = []

        if self.enable_code_execution:
            tools.append(types.Tool(code_execution=types.CodeExecution()))

        if self.enable_google_search:
            tools.append(types.Tool(google_search=types.GoogleSearch()))

        return tools if tools else None

    async def generate_plan_stream(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Generate plan using Gemini with streaming and advanced features."""
        prompt = self._build_goal_prompt(goal, context)

        # Build parts with attachments
        parts = []

        # Add attached files
        for file_path in self.attached_files:
            try:
                parts.append(self._create_file_part(file_path))
            except Exception as e:
                parts.append(types.Part(text=f"[Failed to attach {file_path.name}: {e}]"))

        # Add the text prompt
        parts.append(types.Part(text=prompt))

        # Reset and store new conversation
        self._history = [
            types.Content(role="user", parts=parts)
        ]

        # Build config
        config = types.GenerateContentConfig(
            system_instruction=PLANNING_SYSTEM_PROMPT,
            tools=self._build_tools(),
        )

        full_response = ""
        stream = await self.client.aio.models.generate_content_stream(
            model=self.model_id,
            contents=self._history,
            config=config,
        )

        async for chunk in stream:
            # Handle text response
            if chunk.text:
                full_response += chunk.text
                yield chunk.text

            # Handle code execution results
            if hasattr(chunk, 'candidates') and chunk.candidates:
                for candidate in chunk.candidates:
                    if hasattr(candidate, 'content') and candidate.content:
                        for part in candidate.content.parts:
                            if hasattr(part, 'executable_code') and part.executable_code:
                                code = part.executable_code.code
                                yield f"\n```python\n{code}\n```\n"
                            if hasattr(part, 'code_execution_result') and part.code_execution_result:
                                result = part.code_execution_result.output
                                yield f"\n**Code Output:**\n```\n{result}\n```\n"

        # Store response in history
        self._history.append(
            types.Content(role="model", parts=[types.Part(text=full_response)])
        )

        # Clear attachments after use
        self.clear_attachments()

    async def refine_plan_stream(
        self,
        feedback: str
    ) -> AsyncIterator[str]:
        """Refine plan using Gemini with streaming."""
        if not self._history:
            yield "Error: No previous plan to refine"
            return

        refinement_prompt = self._build_refinement_prompt(feedback)

        # Build parts with any new attachments
        parts = []
        for file_path in self.attached_files:
            try:
                parts.append(self._create_file_part(file_path))
            except Exception as e:
                parts.append(types.Part(text=f"[Failed to attach {file_path.name}: {e}]"))
        parts.append(types.Part(text=refinement_prompt))

        self._history.append(
            types.Content(role="user", parts=parts)
        )

        config = types.GenerateContentConfig(
            system_instruction=PLANNING_SYSTEM_PROMPT,
            tools=self._build_tools(),
        )

        full_response = ""
        stream = await self.client.aio.models.generate_content_stream(
            model=self.model_id,
            contents=self._history,
            config=config,
        )

        async for chunk in stream:
            if chunk.text:
                full_response += chunk.text
                yield chunk.text

        self._history.append(
            types.Content(role="model", parts=[types.Part(text=full_response)])
        )

        self.clear_attachments()

    async def execute_code(self, code: str) -> AsyncIterator[str]:
        """Execute Python code using Gemini's code execution."""
        prompt = f"Execute this Python code and show the result:\n```python\n{code}\n```"

        config = types.GenerateContentConfig(
            tools=[types.Tool(code_execution=types.CodeExecution())],
        )

        stream = await self.client.aio.models.generate_content_stream(
            model=self.model_id,
            contents=[types.Content(role="user", parts=[types.Part(text=prompt)])],
            config=config,
        )

        async for chunk in stream:
            if chunk.text:
                yield chunk.text
            if hasattr(chunk, 'candidates') and chunk.candidates:
                for candidate in chunk.candidates:
                    if hasattr(candidate, 'content') and candidate.content:
                        for part in candidate.content.parts:
                            if hasattr(part, 'code_execution_result') and part.code_execution_result:
                                yield f"\n**Output:**\n{part.code_execution_result.output}\n"

    async def search_and_answer(self, query: str) -> AsyncIterator[str]:
        """Search the web using Google Search and answer."""
        config = types.GenerateContentConfig(
            tools=[types.Tool(google_search=types.GoogleSearch())],
        )

        stream = await self.client.aio.models.generate_content_stream(
            model=self.model_id,
            contents=[types.Content(role="user", parts=[types.Part(text=query)])],
            config=config,
        )

        async for chunk in stream:
            if chunk.text:
                yield chunk.text

    @classmethod
    def get_default_model(cls) -> str:
        """Get default Gemini model."""
        return "gemini-2.0-flash"

    @classmethod
    def get_available_models(cls) -> List[str]:
        """Get available Gemini models."""
        return [
            "gemini-2.0-flash",
            "gemini-2.0-flash-lite",
            "gemini-2.5-flash",
            "gemini-2.5-pro",
        ]
