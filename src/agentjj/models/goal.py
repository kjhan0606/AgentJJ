"""Project goal and execution plan models."""

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any


class StepStatus(Enum):
    """Status of an execution step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    WAITING_APPROVAL = "waiting_approval"


class PhaseStatus(Enum):
    """Status of a phase."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


class GoalStatus(Enum):
    """Status of a project goal."""
    DRAFT = "draft"
    PLANNING = "planning"
    PLANNED = "planned"
    EXECUTING = "executing"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class ExecutionStep:
    """A single execution step within a phase."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    description: str = ""
    instruction: str = ""  # The actual instruction for Claude
    status: StepStatus = StepStatus.PENDING
    requires_approval: bool = True

    # Execution results
    output: str = ""
    error: str = ""
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Dependencies
    depends_on: List[str] = field(default_factory=list)  # Step IDs

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "instruction": self.instruction,
            "status": self.status.value,
            "requires_approval": self.requires_approval,
            "output": self.output,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "depends_on": self.depends_on,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ExecutionStep":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data.get("name", ""),
            description=data.get("description", ""),
            instruction=data.get("instruction", ""),
            status=StepStatus(data.get("status", "pending")),
            requires_approval=data.get("requires_approval", True),
            output=data.get("output", ""),
            error=data.get("error", ""),
            started_at=datetime.fromisoformat(data["started_at"]) if data.get("started_at") else None,
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            depends_on=data.get("depends_on", []),
        )


@dataclass
class Phase:
    """A phase containing multiple steps."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    description: str = ""
    objective: str = ""  # What this phase aims to achieve
    steps: List[ExecutionStep] = field(default_factory=list)
    status: PhaseStatus = PhaseStatus.PENDING
    order: int = 0

    @property
    def progress(self) -> float:
        """Calculate phase progress (0.0 - 1.0)."""
        if not self.steps:
            return 0.0
        completed = sum(1 for s in self.steps if s.status == StepStatus.COMPLETED)
        return completed / len(self.steps)

    @property
    def current_step(self) -> Optional[ExecutionStep]:
        """Get the current active step."""
        for step in self.steps:
            if step.status in (StepStatus.RUNNING, StepStatus.WAITING_APPROVAL):
                return step
        # Return first pending step
        for step in self.steps:
            if step.status == StepStatus.PENDING:
                return step
        return None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "objective": self.objective,
            "steps": [s.to_dict() for s in self.steps],
            "status": self.status.value,
            "order": self.order,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Phase":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data.get("name", ""),
            description=data.get("description", ""),
            objective=data.get("objective", ""),
            steps=[ExecutionStep.from_dict(s) for s in data.get("steps", [])],
            status=PhaseStatus(data.get("status", "pending")),
            order=data.get("order", 0),
        )


@dataclass
class ExecutionPlan:
    """A complete execution plan for achieving a goal."""
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    phases: List[Phase] = field(default_factory=list)
    summary: str = ""  # High-level summary of the plan
    estimated_steps: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    approved: bool = False
    approved_at: Optional[datetime] = None

    @property
    def total_steps(self) -> int:
        """Total number of steps across all phases."""
        return sum(len(p.steps) for p in self.phases)

    @property
    def completed_steps(self) -> int:
        """Number of completed steps."""
        return sum(
            1 for p in self.phases
            for s in p.steps
            if s.status == StepStatus.COMPLETED
        )

    @property
    def progress(self) -> float:
        """Overall progress (0.0 - 1.0)."""
        total = self.total_steps
        if total == 0:
            return 0.0
        return self.completed_steps / total

    @property
    def current_phase(self) -> Optional[Phase]:
        """Get the current active phase."""
        for phase in self.phases:
            if phase.status == PhaseStatus.IN_PROGRESS:
                return phase
        # Return first pending phase
        for phase in self.phases:
            if phase.status == PhaseStatus.PENDING:
                return phase
        return None

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "phases": [p.to_dict() for p in self.phases],
            "summary": self.summary,
            "estimated_steps": self.estimated_steps,
            "created_at": self.created_at.isoformat(),
            "approved": self.approved,
            "approved_at": self.approved_at.isoformat() if self.approved_at else None,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ExecutionPlan":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            phases=[Phase.from_dict(p) for p in data.get("phases", [])],
            summary=data.get("summary", ""),
            estimated_steps=data.get("estimated_steps", 0),
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.now(),
            approved=data.get("approved", False),
            approved_at=datetime.fromisoformat(data["approved_at"]) if data.get("approved_at") else None,
        )


@dataclass
class ProjectGoal:
    """A project goal that drives the execution."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    description: str = ""  # Detailed description of what to achieve
    context: str = ""  # Additional context (files, requirements, etc.)
    constraints: List[str] = field(default_factory=list)  # Things to avoid or respect
    success_criteria: List[str] = field(default_factory=list)  # How to know it's done

    status: GoalStatus = GoalStatus.DRAFT
    plan: Optional[ExecutionPlan] = None

    # Metadata
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None

    # Execution history
    execution_log: List[Dict[str, Any]] = field(default_factory=list)

    @property
    def progress(self) -> float:
        """Get overall goal progress."""
        if self.plan:
            return self.plan.progress
        return 0.0

    @property
    def is_active(self) -> bool:
        """Check if goal is actively being worked on."""
        return self.status in (GoalStatus.PLANNING, GoalStatus.EXECUTING)

    def add_log(self, event: str, details: str = "") -> None:
        """Add an entry to the execution log."""
        self.execution_log.append({
            "timestamp": datetime.now().isoformat(),
            "event": event,
            "details": details,
        })
        self.updated_at = datetime.now()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "context": self.context,
            "constraints": self.constraints,
            "success_criteria": self.success_criteria,
            "status": self.status.value,
            "plan": self.plan.to_dict() if self.plan else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "execution_log": self.execution_log,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ProjectGoal":
        return cls(
            id=data.get("id", str(uuid.uuid4())),
            title=data.get("title", ""),
            description=data.get("description", ""),
            context=data.get("context", ""),
            constraints=data.get("constraints", []),
            success_criteria=data.get("success_criteria", []),
            status=GoalStatus(data.get("status", "draft")),
            plan=ExecutionPlan.from_dict(data["plan"]) if data.get("plan") else None,
            created_at=datetime.fromisoformat(data["created_at"]) if data.get("created_at") else datetime.now(),
            updated_at=datetime.fromisoformat(data["updated_at"]) if data.get("updated_at") else datetime.now(),
            completed_at=datetime.fromisoformat(data["completed_at"]) if data.get("completed_at") else None,
            execution_log=data.get("execution_log", []),
        )
