"""Prompt chaining for multi-step workflows."""

import json
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any
from enum import Enum


class ChainStepStatus(Enum):
    """Status of a chain step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class ChainStep:
    """A single step in a prompt chain."""
    id: str
    prompt: str
    description: str = ""
    wait_for_approval: bool = True
    use_previous_output: bool = True
    status: ChainStepStatus = ChainStepStatus.PENDING
    output: str = ""
    error: str = ""
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "prompt": self.prompt,
            "description": self.description,
            "wait_for_approval": self.wait_for_approval,
            "use_previous_output": self.use_previous_output,
            "status": self.status.value,
            "output": self.output,
            "error": self.error,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ChainStep":
        return cls(
            id=data["id"],
            prompt=data["prompt"],
            description=data.get("description", ""),
            wait_for_approval=data.get("wait_for_approval", True),
            use_previous_output=data.get("use_previous_output", True),
            status=ChainStepStatus(data.get("status", "pending")),
            output=data.get("output", ""),
            error=data.get("error", ""),
        )


@dataclass
class PromptChain:
    """A chain of prompts to execute sequentially."""
    id: str
    name: str
    description: str = ""
    steps: List[ChainStep] = field(default_factory=list)
    current_step: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    variables: Dict[str, str] = field(default_factory=dict)

    @property
    def is_complete(self) -> bool:
        """Check if all steps are completed."""
        return all(
            s.status in (ChainStepStatus.COMPLETED, ChainStepStatus.SKIPPED)
            for s in self.steps
        )

    @property
    def progress(self) -> float:
        """Get progress percentage."""
        if not self.steps:
            return 100.0
        completed = sum(
            1 for s in self.steps
            if s.status in (ChainStepStatus.COMPLETED, ChainStepStatus.SKIPPED)
        )
        return (completed / len(self.steps)) * 100

    def get_current_step(self) -> Optional[ChainStep]:
        """Get the current pending step."""
        for step in self.steps:
            if step.status == ChainStepStatus.PENDING:
                return step
        return None

    def get_previous_output(self) -> str:
        """Get output from the previous completed step."""
        for i in range(len(self.steps) - 1, -1, -1):
            if self.steps[i].status == ChainStepStatus.COMPLETED:
                return self.steps[i].output
        return ""

    def substitute_variables(self, text: str) -> str:
        """Substitute variables in text."""
        result = text
        for key, value in self.variables.items():
            result = result.replace(f"{{{key}}}", value)

        # Substitute special variables
        result = result.replace("{previous_output}", self.get_previous_output())
        return result

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "steps": [s.to_dict() for s in self.steps],
            "current_step": self.current_step,
            "created_at": self.created_at.isoformat(),
            "variables": self.variables,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PromptChain":
        return cls(
            id=data["id"],
            name=data["name"],
            description=data.get("description", ""),
            steps=[ChainStep.from_dict(s) for s in data.get("steps", [])],
            current_step=data.get("current_step", 0),
            created_at=datetime.fromisoformat(data["created_at"]),
            variables=data.get("variables", {}),
        )


# Pre-built chain templates
CHAIN_TEMPLATES = {
    "code_review_fix": PromptChain(
        id="code_review_fix",
        name="Code Review & Fix",
        description="코드 리뷰 후 자동 수정",
        steps=[
            ChainStep(
                id="review",
                prompt="{file} 파일을 리뷰하고 문제점을 찾아줘",
                description="코드 리뷰",
            ),
            ChainStep(
                id="fix",
                prompt="위에서 찾은 문제점들을 수정해줘",
                description="문제 수정",
                use_previous_output=True,
            ),
            ChainStep(
                id="test",
                prompt="수정된 코드에 대한 테스트를 작성해줘",
                description="테스트 작성",
                use_previous_output=True,
            ),
        ],
    ),
    "feature_development": PromptChain(
        id="feature_development",
        name="Feature Development",
        description="새 기능 개발 워크플로우",
        steps=[
            ChainStep(
                id="plan",
                prompt="{feature} 기능 구현 계획을 세워줘",
                description="계획 수립",
            ),
            ChainStep(
                id="implement",
                prompt="위 계획대로 구현해줘",
                description="구현",
                use_previous_output=True,
            ),
            ChainStep(
                id="test",
                prompt="구현한 기능에 대한 테스트를 작성해줘",
                description="테스트 작성",
                use_previous_output=True,
            ),
            ChainStep(
                id="document",
                prompt="구현한 기능에 대한 문서를 작성해줘",
                description="문서화",
                use_previous_output=True,
            ),
        ],
    ),
    "bug_fix": PromptChain(
        id="bug_fix",
        name="Bug Fix Workflow",
        description="버그 수정 워크플로우",
        steps=[
            ChainStep(
                id="analyze",
                prompt="{error} 에러를 분석해줘",
                description="에러 분석",
            ),
            ChainStep(
                id="fix",
                prompt="분석한 내용을 바탕으로 버그를 수정해줘",
                description="버그 수정",
                use_previous_output=True,
            ),
            ChainStep(
                id="verify",
                prompt="수정이 제대로 되었는지 확인해줘",
                description="검증",
                use_previous_output=True,
            ),
        ],
    ),
    "refactoring": PromptChain(
        id="refactoring",
        name="Refactoring Workflow",
        description="리팩토링 워크플로우",
        steps=[
            ChainStep(
                id="analyze",
                prompt="{file} 파일의 코드 품질을 분석해줘",
                description="코드 분석",
            ),
            ChainStep(
                id="plan",
                prompt="분석을 바탕으로 리팩토링 계획을 세워줘",
                description="계획 수립",
                use_previous_output=True,
            ),
            ChainStep(
                id="refactor",
                prompt="계획대로 리팩토링을 진행해줘",
                description="리팩토링",
                use_previous_output=True,
            ),
            ChainStep(
                id="test",
                prompt="리팩토링 후 기존 기능이 정상 동작하는지 테스트해줘",
                description="회귀 테스트",
                use_previous_output=True,
            ),
        ],
    ),
}


class ChainManager:
    """Manager for prompt chains."""

    def __init__(self, data_dir: Path):
        """Initialize the chain manager."""
        self.data_dir = data_dir
        self.chains_file = data_dir / "chains.json"
        self.chains: Dict[str, PromptChain] = {}
        self.active_chain: Optional[PromptChain] = None
        self._load()

    def _load(self) -> None:
        """Load chains from file."""
        if self.chains_file.exists():
            try:
                with open(self.chains_file, "r") as f:
                    data = json.load(f)
                for item in data:
                    chain = PromptChain.from_dict(item)
                    self.chains[chain.id] = chain
            except Exception:
                pass

    def save(self) -> None:
        """Save chains to file."""
        data = [c.to_dict() for c in self.chains.values()]
        with open(self.chains_file, "w") as f:
            json.dump(data, f, indent=2)

    def create_from_template(
        self,
        template_id: str,
        variables: Optional[Dict[str, str]] = None
    ) -> Optional[PromptChain]:
        """Create a chain from a template."""
        import uuid
        import copy

        template = CHAIN_TEMPLATES.get(template_id)
        if not template:
            return None

        chain = copy.deepcopy(template)
        chain.id = uuid.uuid4().hex[:8]
        chain.created_at = datetime.now()

        if variables:
            chain.variables = variables

        self.chains[chain.id] = chain
        self.save()
        return chain

    def create_custom(
        self,
        name: str,
        steps: List[Dict[str, Any]],
        description: str = ""
    ) -> PromptChain:
        """Create a custom chain."""
        import uuid

        chain = PromptChain(
            id=uuid.uuid4().hex[:8],
            name=name,
            description=description,
            steps=[
                ChainStep(
                    id=f"step_{i}",
                    prompt=s["prompt"],
                    description=s.get("description", ""),
                    wait_for_approval=s.get("wait_for_approval", True),
                    use_previous_output=s.get("use_previous_output", i > 0),
                )
                for i, s in enumerate(steps)
            ],
        )

        self.chains[chain.id] = chain
        self.save()
        return chain

    def get_templates(self) -> List[PromptChain]:
        """Get available templates."""
        return list(CHAIN_TEMPLATES.values())

    def get_chain(self, chain_id: str) -> Optional[PromptChain]:
        """Get a chain by ID."""
        return self.chains.get(chain_id)

    def delete_chain(self, chain_id: str) -> bool:
        """Delete a chain."""
        if chain_id in self.chains:
            del self.chains[chain_id]
            self.save()
            return True
        return False

    def set_active(self, chain_id: str) -> bool:
        """Set the active chain."""
        chain = self.chains.get(chain_id)
        if chain:
            self.active_chain = chain
            return True
        return False

    def clear_active(self) -> None:
        """Clear the active chain."""
        self.active_chain = None


# Global instance
_chain_manager: Optional[ChainManager] = None


def get_chain_manager(data_dir: Optional[Path] = None) -> ChainManager:
    """Get the global chain manager instance."""
    global _chain_manager
    if _chain_manager is None:
        if data_dir is None:
            import os
            data_dir = Path(os.path.expanduser("~/.config/agentjj"))
            data_dir.mkdir(parents=True, exist_ok=True)
        _chain_manager = ChainManager(data_dir)
    return _chain_manager
