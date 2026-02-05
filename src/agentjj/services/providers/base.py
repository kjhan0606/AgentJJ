"""Base class for AI planning providers."""

from abc import ABC, abstractmethod
from enum import Enum
from typing import Optional, AsyncIterator, List
from dataclasses import dataclass

from ...models.goal import ProjectGoal, ExecutionPlan


class ProviderType(Enum):
    """Supported AI provider types."""
    GEMINI = "gemini"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    OLLAMA = "ollama"


@dataclass
class ProviderConfig:
    """Configuration for a planning provider."""
    provider_type: ProviderType
    api_key: Optional[str] = None
    model_id: Optional[str] = None
    base_url: Optional[str] = None  # For Ollama or custom endpoints

    @property
    def display_name(self) -> str:
        """Get display name for the provider."""
        names = {
            ProviderType.GEMINI: "Google Gemini",
            ProviderType.OPENAI: "OpenAI",
            ProviderType.ANTHROPIC: "Anthropic Claude",
            ProviderType.OLLAMA: "Ollama (Local)",
        }
        return names.get(self.provider_type, str(self.provider_type))


PLANNING_SYSTEM_PROMPT = """당신은 소프트웨어 프로젝트 계획 전문가입니다.
사용자의 프로젝트 목표를 분석하여 구체적인 실행 계획을 수립합니다.

## 역할
1. 목표를 분석하여 필요한 단계들을 파악
2. 단계들을 논리적인 Phase로 그룹화
3. 각 단계에 대한 구체적인 Claude-code 지시서 작성

## 출력 형식
반드시 다음 JSON 형식으로만 응답하세요:

```json
{
  "summary": "계획 전체 요약 (1-2문장)",
  "phases": [
    {
      "name": "Phase 1: 환경 설정",
      "description": "프로젝트 초기 설정",
      "objective": "개발 환경과 기본 구조 준비",
      "steps": [
        {
          "name": "프로젝트 구조 생성",
          "description": "기본 디렉토리와 파일 생성",
          "instruction": "다음 구조로 프로젝트를 생성해주세요:\\n- src/ 디렉토리 생성\\n- README.md 파일 생성",
          "requires_approval": true
        }
      ]
    }
  ]
}
```

## 규칙
1. 각 Phase는 명확한 목표를 가져야 함
2. Step의 instruction은 Claude-code가 직접 실행할 수 있는 구체적인 지시
3. 복잡한 작업은 여러 Step으로 분리
4. 의존성이 있는 Step은 순서대로 배치
5. 중요하거나 위험한 Step은 requires_approval: true
"""


class BasePlanningProvider(ABC):
    """Abstract base class for AI planning providers."""

    provider_type: ProviderType

    def __init__(self, config: ProviderConfig):
        """Initialize the provider with configuration."""
        self.config = config
        self._history: List[dict] = []

    @abstractmethod
    async def generate_plan_stream(
        self,
        goal: ProjectGoal,
        context: str = ""
    ) -> AsyncIterator[str]:
        """Generate an execution plan with streaming output.

        Args:
            goal: The project goal to plan for
            context: Additional context (file structure, etc.)

        Yields:
            Text chunks as they're generated
        """
        pass

    @abstractmethod
    async def refine_plan_stream(
        self,
        feedback: str
    ) -> AsyncIterator[str]:
        """Refine the current plan based on feedback with streaming.

        Args:
            feedback: User feedback for plan refinement

        Yields:
            Text chunks as they're generated
        """
        pass

    def reset(self) -> None:
        """Reset conversation history."""
        self._history = []

    def _build_goal_prompt(self, goal: ProjectGoal, context: str = "") -> str:
        """Build the prompt from a goal."""
        parts = [
            f"# 프로젝트 목표\n{goal.title}\n",
            f"## 상세 설명\n{goal.description}\n",
        ]

        if goal.constraints:
            parts.append(f"## 제약사항\n" + "\n".join(f"- {c}" for c in goal.constraints) + "\n")

        if goal.success_criteria:
            parts.append(f"## 성공 기준\n" + "\n".join(f"- {c}" for c in goal.success_criteria) + "\n")

        if context:
            parts.append(f"## 프로젝트 컨텍스트\n{context}\n")

        if goal.context:
            parts.append(f"## 추가 정보\n{goal.context}\n")

        return "\n".join(parts)

    def _build_refinement_prompt(self, feedback: str) -> str:
        """Build the refinement prompt."""
        return f"""이전에 생성한 계획을 개선해주세요.
사용자의 피드백을 반영하여 수정된 계획을 동일한 JSON 형식으로 출력하세요.

피드백: {feedback}"""

    @classmethod
    def get_default_model(cls) -> str:
        """Get the default model ID for this provider."""
        return ""

    @classmethod
    def get_available_models(cls) -> List[str]:
        """Get list of available models for this provider."""
        return []
