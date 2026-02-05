"""Gemini API service for generating Claude-code instructions."""

import json
import re
from typing import AsyncIterator, List, Optional, Tuple

from google import genai
from google.genai import types

from ..models.messages import Message, MessageRole

SYSTEM_PROMPT = """당신은 사용자의 요청을 Claude-code CLI 지시서로 변환하는 전문가입니다.

## 파일 요청 기능
작업에 필요한 파일이 있다면, 지시서를 생성하기 전에 먼저 파일을 요청할 수 있습니다.
파일이 필요하면 다음 JSON 형식으로만 응답하세요:

```json
{"request_files": ["파일경로1", "파일경로2"]}
```

예시:
- 사용자가 "app.py 버그 수정해줘"라고 하면 → {"request_files": ["app.py"]}
- 사용자가 "테스트 추가해줘"라고 하면 → {"request_files": ["src/main.py", "tests/"]}

파일 내용을 받은 후에는 구체적인 지시서를 생성하세요.

## 지시서 생성 규칙
1. 지시서는 한국어로 작성
2. 구체적이고 실행 가능한 단계로 분해
3. 필요한 파일 경로나 컨텍스트 포함
4. 지시서만 출력하고, 다른 설명은 하지 마세요
5. 마크다운 코드 블록 없이 순수 텍스트로 작성

## 컨텍스트 정보
- "[Claude 실행 결과]"로 시작하는 메시지는 이전 지시서의 실행 결과입니다.
- "[작업 디렉토리 정보]"로 시작하는 메시지는 현재 작업 디렉토리의 파일 구조입니다.
- "[파일 내용]"으로 시작하는 메시지는 특정 파일의 내용입니다.
- "[자동 로드된 파일]"로 시작하는 메시지는 당신이 요청한 파일의 내용입니다.

이 정보들을 참고하여 더 정확한 지시서를 생성하세요.

## 예시
사용자 요청: "hello world 출력하는 Python 파일 만들어줘"
지시서:
현재 디렉토리에 hello.py 파일을 생성해주세요.
내용은 "Hello, World!"를 출력하는 간단한 Python 스크립트입니다.
print("Hello, World!") 한 줄만 포함하면 됩니다.
"""


class FileRequest:
    """Represents a file request from Gemini."""

    def __init__(self, files: List[str]):
        self.files = files

    @classmethod
    def parse(cls, text: str) -> Optional["FileRequest"]:
        """Parse a file request from text."""
        # Try to find JSON in the text
        # Pattern 1: ```json {...} ```
        json_match = re.search(r'```json\s*(\{[^`]+\})\s*```', text, re.DOTALL)
        if json_match:
            try:
                data = json.loads(json_match.group(1))
                if "request_files" in data:
                    return cls(data["request_files"])
            except json.JSONDecodeError:
                pass

        # Pattern 2: Just {...} on its own
        json_match = re.search(r'\{\s*"request_files"\s*:\s*\[([^\]]+)\]\s*\}', text)
        if json_match:
            try:
                data = json.loads(json_match.group(0))
                if "request_files" in data:
                    return cls(data["request_files"])
            except json.JSONDecodeError:
                pass

        return None


class GeminiService:
    """Service for interacting with the Gemini API."""

    def __init__(self, api_key: str, model_id: str = "gemini-2.0-flash"):
        """Initialize the Gemini service."""
        self.client = genai.Client(api_key=api_key)
        self.api_key = api_key
        self._model_id = model_id
        self.history: List[types.Content] = []

    @property
    def model_id(self) -> str:
        """Get the current model ID."""
        return self._model_id

    def set_model(self, model_id: str) -> None:
        """Change the Gemini model."""
        self._model_id = model_id

    def reset_chat(self) -> None:
        """Reset the chat history."""
        self.history = []

    def load_history(self, messages: List[Message]) -> None:
        """Load history from Message objects."""
        self.history = []
        for msg in messages:
            if msg.role == MessageRole.USER:
                role = "user"
            elif msg.role == MessageRole.CLAUDE_RESULT:
                role = "user"  # Claude results are sent as user messages
            else:
                role = "model"
            self.history.append(
                types.Content(role=role, parts=[types.Part(text=msg.content)])
            )

    async def generate_instruction(self, user_request: str) -> str:
        """Generate a Claude-code instruction from a user request."""
        # Add user message to history
        self.history.append(
            types.Content(role="user", parts=[types.Part(text=user_request)])
        )

        response = await self.client.aio.models.generate_content(
            model=self._model_id,
            contents=self.history,
            config=types.GenerateContentConfig(
                system_instruction=self._get_system_prompt(),
            ),
        )

        result_text = response.text or ""

        # Add assistant response to history
        self.history.append(
            types.Content(role="model", parts=[types.Part(text=result_text)])
        )

        return result_text

    async def generate_instruction_stream(
        self, user_request: str
    ) -> AsyncIterator[str]:
        """Generate a Claude-code instruction with streaming."""
        # Add user message to history
        self.history.append(
            types.Content(role="user", parts=[types.Part(text=user_request)])
        )

        full_response = ""
        async for chunk in self.client.aio.models.generate_content_stream(
            model=self._model_id,
            contents=self.history,
            config=types.GenerateContentConfig(
                system_instruction=self._get_system_prompt(),
            ),
        ):
            if chunk.text:
                full_response += chunk.text
                yield chunk.text

        # Add assistant response to history
        self.history.append(
            types.Content(role="model", parts=[types.Part(text=full_response)])
        )

    async def generate_with_file_request(
        self, user_request: str
    ) -> Tuple[Optional[FileRequest], str]:
        """Generate response, checking for file requests first.

        Returns:
            Tuple of (FileRequest if files requested, response text)
        """
        # Add user message to history
        self.history.append(
            types.Content(role="user", parts=[types.Part(text=user_request)])
        )

        response = await self.client.aio.models.generate_content(
            model=self._model_id,
            contents=self.history,
            config=types.GenerateContentConfig(
                system_instruction=self._get_system_prompt(),
            ),
        )

        result_text = response.text or ""

        # Add assistant response to history
        self.history.append(
            types.Content(role="model", parts=[types.Part(text=result_text)])
        )

        # Check if this is a file request
        file_request = FileRequest.parse(result_text)

        return file_request, result_text

    async def continue_after_files(self, file_contents: str) -> AsyncIterator[str]:
        """Continue generation after receiving requested files.

        Args:
            file_contents: Formatted string with file contents
        """
        # Add file contents as user message
        self.history.append(
            types.Content(role="user", parts=[types.Part(text=file_contents)])
        )

        full_response = ""
        async for chunk in self.client.aio.models.generate_content_stream(
            model=self._model_id,
            contents=self.history,
            config=types.GenerateContentConfig(
                system_instruction=self._get_system_prompt(),
            ),
        ):
            if chunk.text:
                full_response += chunk.text
                yield chunk.text

        # Add assistant response to history
        self.history.append(
            types.Content(role="model", parts=[types.Part(text=full_response)])
        )

    def add_claude_result(self, result: str, truncate_length: int = 4000) -> None:
        """Add Claude execution result to history for context.

        Args:
            result: The Claude execution output
            truncate_length: Maximum length of result to include (to avoid token limits)
        """
        # Truncate if too long
        if len(result) > truncate_length:
            result = result[:truncate_length] + "\n... (결과가 너무 길어 일부만 포함됨)"

        formatted_result = f"[Claude 실행 결과]\n{result}"

        # Add as user message so Gemini can reference it
        self.history.append(
            types.Content(role="user", parts=[types.Part(text=formatted_result)])
        )

    def add_directory_context(self, context: str) -> None:
        """Add working directory context to history.

        Args:
            context: Directory structure and file information
        """
        # Add as user message for context
        self.history.append(
            types.Content(role="user", parts=[types.Part(text=context)])
        )

    def add_file_content(self, file_path: str, content: str) -> None:
        """Add file content to history for context.

        Args:
            file_path: Path to the file
            content: Content of the file
        """
        formatted = f"[파일 내용: {file_path}]\n{content}"

        # Truncate if too long
        if len(formatted) > 8000:
            formatted = formatted[:8000] + "\n... (내용이 너무 길어 일부만 포함됨)"

        self.history.append(
            types.Content(role="user", parts=[types.Part(text=formatted)])
        )

    def add_auto_loaded_files(self, files_content: dict) -> str:
        """Add auto-loaded file contents to history.

        Args:
            files_content: Dict mapping file paths to their contents

        Returns:
            Formatted string that was added to history
        """
        parts = ["[자동 로드된 파일]"]
        for path, content in files_content.items():
            if content.startswith("[오류]"):
                parts.append(f"\n--- {path} ---\n{content}")
            else:
                # Truncate individual files if too long
                if len(content) > 5000:
                    content = content[:5000] + "\n... (내용이 너무 길어 일부만 포함됨)"
                parts.append(f"\n--- {path} ---\n{content}")

        formatted = "\n".join(parts)

        # Truncate total if too long
        if len(formatted) > 15000:
            formatted = formatted[:15000] + "\n... (전체 내용이 너무 길어 일부만 포함됨)"

        self.history.append(
            types.Content(role="user", parts=[types.Part(text=formatted)])
        )

        return formatted

    def get_history(self) -> List[Message]:
        """Get the chat history as Message objects."""
        messages = []
        for content in self.history:
            if content.role == "user":
                text = "".join(
                    part.text for part in content.parts if hasattr(part, "text") and part.text
                )
                if text.startswith("[Claude 실행 결과]"):
                    role = MessageRole.CLAUDE_RESULT
                else:
                    role = MessageRole.USER
            else:
                role = MessageRole.ASSISTANT
                text = "".join(
                    part.text for part in content.parts if hasattr(part, "text") and part.text
                )
            messages.append(Message(role=role, content=text))
        return messages

    def add_image_context(self, image_data: dict) -> None:
        """Add image data to history for multimodal input.

        Args:
            image_data: Dict with 'mime_type' and 'data' (base64 encoded)
        """
        parts = []

        # Add image part
        if "data" in image_data and "mime_type" in image_data:
            parts.append(types.Part(
                inline_data=types.Blob(
                    mime_type=image_data["mime_type"],
                    data=image_data["data"]
                )
            ))

        # Add text description
        parts.append(types.Part(text="[이미지가 첨부되었습니다. 이미지를 참고하여 지시서를 생성하세요.]"))

        self.history.append(
            types.Content(role="user", parts=parts)
        )

    def set_custom_system_prompt(self, prompt: str) -> None:
        """Set a custom system prompt for this session.

        Args:
            prompt: Custom system prompt to use
        """
        self._custom_system_prompt = prompt

    def _get_system_prompt(self) -> str:
        """Get the current system prompt."""
        if hasattr(self, "_custom_system_prompt") and self._custom_system_prompt:
            return self._custom_system_prompt + "\n\n" + SYSTEM_PROMPT
        return SYSTEM_PROMPT
