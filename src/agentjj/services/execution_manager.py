"""Execution manager - Orchestrates step-by-step execution of plans."""

import asyncio
from datetime import datetime
from typing import Optional, Callable, Awaitable, AsyncIterator
from dataclasses import dataclass
from enum import Enum

from ..models.goal import (
    ProjectGoal, ExecutionPlan, Phase, ExecutionStep,
    GoalStatus, PhaseStatus, StepStatus
)
from .claude_service import ClaudeService


class ExecutionEvent(Enum):
    """Events during execution."""
    GOAL_STARTED = "goal_started"
    PHASE_STARTED = "phase_started"
    PHASE_COMPLETED = "phase_completed"
    STEP_STARTED = "step_started"
    STEP_OUTPUT = "step_output"
    STEP_COMPLETED = "step_completed"
    STEP_FAILED = "step_failed"
    STEP_WAITING_APPROVAL = "step_waiting_approval"
    GOAL_COMPLETED = "goal_completed"
    GOAL_FAILED = "goal_failed"
    GOAL_PAUSED = "goal_paused"


@dataclass
class ExecutionCallback:
    """Callbacks for execution events."""
    on_event: Optional[Callable[[ExecutionEvent, dict], Awaitable[None]]] = None
    on_output: Optional[Callable[[str], Awaitable[None]]] = None
    on_approval_needed: Optional[Callable[[ExecutionStep], Awaitable[bool]]] = None


class ExecutionManager:
    """Manager for executing project goals step by step."""

    def __init__(
        self,
        claude_service: ClaudeService,
        callbacks: Optional[ExecutionCallback] = None
    ):
        """Initialize the execution manager.

        Args:
            claude_service: Service for executing Claude commands
            callbacks: Optional callbacks for execution events
        """
        self.claude_service = claude_service
        self.callbacks = callbacks or ExecutionCallback()

        self._current_goal: Optional[ProjectGoal] = None
        self._is_running = False
        self._is_paused = False
        self._cancel_requested = False

    @property
    def is_running(self) -> bool:
        """Check if execution is in progress."""
        return self._is_running

    @property
    def is_paused(self) -> bool:
        """Check if execution is paused."""
        return self._is_paused

    @property
    def current_goal(self) -> Optional[ProjectGoal]:
        """Get the current goal being executed."""
        return self._current_goal

    async def _emit_event(self, event: ExecutionEvent, data: dict = None) -> None:
        """Emit an execution event."""
        if self.callbacks.on_event:
            await self.callbacks.on_event(event, data or {})

    async def _emit_output(self, output: str) -> None:
        """Emit execution output."""
        if self.callbacks.on_output:
            await self.callbacks.on_output(output)

    async def _request_approval(self, step: ExecutionStep) -> bool:
        """Request approval for a step."""
        if self.callbacks.on_approval_needed:
            return await self.callbacks.on_approval_needed(step)
        return True  # Auto-approve if no callback

    async def execute_goal(self, goal: ProjectGoal) -> bool:
        """Execute a project goal.

        Args:
            goal: The goal to execute

        Returns:
            True if goal completed successfully
        """
        if not goal.plan or not goal.plan.approved:
            return False

        self._current_goal = goal
        self._is_running = True
        self._is_paused = False
        self._cancel_requested = False

        goal.status = GoalStatus.EXECUTING
        goal.add_log("execution_started", "목표 실행 시작")

        await self._emit_event(ExecutionEvent.GOAL_STARTED, {
            "goal_id": goal.id,
            "title": goal.title,
        })

        try:
            success = await self._execute_plan(goal)

            if success:
                goal.status = GoalStatus.COMPLETED
                goal.completed_at = datetime.now()
                goal.add_log("execution_completed", "목표 실행 완료")
                await self._emit_event(ExecutionEvent.GOAL_COMPLETED, {
                    "goal_id": goal.id,
                })
            else:
                if self._cancel_requested:
                    goal.status = GoalStatus.PAUSED
                    goal.add_log("execution_paused", "사용자에 의해 일시 중지")
                    await self._emit_event(ExecutionEvent.GOAL_PAUSED, {
                        "goal_id": goal.id,
                    })
                else:
                    goal.status = GoalStatus.FAILED
                    goal.add_log("execution_failed", "목표 실행 실패")
                    await self._emit_event(ExecutionEvent.GOAL_FAILED, {
                        "goal_id": goal.id,
                    })

            return success

        finally:
            self._is_running = False
            self._current_goal = None

    async def _execute_plan(self, goal: ProjectGoal) -> bool:
        """Execute all phases in the plan."""
        plan = goal.plan

        for phase in plan.phases:
            if self._cancel_requested:
                return False

            if phase.status == PhaseStatus.COMPLETED:
                continue  # Skip completed phases

            phase.status = PhaseStatus.IN_PROGRESS
            goal.add_log("phase_started", f"Phase 시작: {phase.name}")

            await self._emit_event(ExecutionEvent.PHASE_STARTED, {
                "phase_id": phase.id,
                "phase_name": phase.name,
                "phase_order": phase.order,
            })

            success = await self._execute_phase(goal, phase)

            if not success:
                phase.status = PhaseStatus.FAILED
                return False

            phase.status = PhaseStatus.COMPLETED
            goal.add_log("phase_completed", f"Phase 완료: {phase.name}")

            await self._emit_event(ExecutionEvent.PHASE_COMPLETED, {
                "phase_id": phase.id,
                "phase_name": phase.name,
            })

        return True

    async def _execute_phase(self, goal: ProjectGoal, phase: Phase) -> bool:
        """Execute all steps in a phase."""
        for step in phase.steps:
            if self._cancel_requested:
                return False

            if step.status == StepStatus.COMPLETED:
                continue  # Skip completed steps

            # Check dependencies
            if not self._check_dependencies(phase, step):
                step.status = StepStatus.SKIPPED
                continue

            success = await self._execute_step(goal, phase, step)

            if not success:
                return False

        return True

    def _check_dependencies(self, phase: Phase, step: ExecutionStep) -> bool:
        """Check if step dependencies are satisfied."""
        for dep_id in step.depends_on:
            for s in phase.steps:
                if s.id == dep_id and s.status != StepStatus.COMPLETED:
                    return False
        return True

    async def _execute_step(
        self,
        goal: ProjectGoal,
        phase: Phase,
        step: ExecutionStep
    ) -> bool:
        """Execute a single step."""
        # Check if approval is needed
        if step.requires_approval:
            step.status = StepStatus.WAITING_APPROVAL
            goal.add_log("step_waiting_approval", f"승인 대기: {step.name}")

            await self._emit_event(ExecutionEvent.STEP_WAITING_APPROVAL, {
                "step_id": step.id,
                "step_name": step.name,
                "instruction": step.instruction,
            })

            approved = await self._request_approval(step)

            if not approved:
                step.status = StepStatus.SKIPPED
                goal.add_log("step_skipped", f"단계 건너뜀: {step.name}")
                return True  # Continue with next step

        # Execute the step
        step.status = StepStatus.RUNNING
        step.started_at = datetime.now()
        goal.add_log("step_started", f"단계 시작: {step.name}")

        await self._emit_event(ExecutionEvent.STEP_STARTED, {
            "step_id": step.id,
            "step_name": step.name,
            "instruction": step.instruction,
        })

        try:
            output_parts = []

            async for chunk in self.claude_service.execute_stream(step.instruction):
                output_parts.append(chunk)
                await self._emit_output(chunk)
                await self._emit_event(ExecutionEvent.STEP_OUTPUT, {
                    "step_id": step.id,
                    "chunk": chunk,
                })

            step.output = "".join(output_parts)
            step.status = StepStatus.COMPLETED
            step.completed_at = datetime.now()
            goal.add_log("step_completed", f"단계 완료: {step.name}")

            await self._emit_event(ExecutionEvent.STEP_COMPLETED, {
                "step_id": step.id,
                "step_name": step.name,
                "output": step.output[:500],  # Truncate for event
            })

            return True

        except Exception as e:
            step.status = StepStatus.FAILED
            step.error = str(e)
            step.completed_at = datetime.now()
            goal.add_log("step_failed", f"단계 실패: {step.name} - {e}")

            await self._emit_event(ExecutionEvent.STEP_FAILED, {
                "step_id": step.id,
                "step_name": step.name,
                "error": str(e),
            })

            return False

    def pause(self) -> None:
        """Pause the current execution."""
        if self._is_running:
            self._is_paused = True
            self._cancel_requested = True

    def cancel(self) -> None:
        """Cancel the current execution."""
        self._cancel_requested = True
        if self.claude_service.is_running:
            asyncio.create_task(self.claude_service.cancel())

    async def resume(self, goal: ProjectGoal) -> bool:
        """Resume execution of a paused goal.

        Args:
            goal: The goal to resume

        Returns:
            True if resumed successfully
        """
        if goal.status != GoalStatus.PAUSED:
            return False

        goal.add_log("execution_resumed", "실행 재개")
        return await self.execute_goal(goal)

    def get_progress(self) -> dict:
        """Get current execution progress."""
        if not self._current_goal or not self._current_goal.plan:
            return {
                "goal": None,
                "phase": None,
                "step": None,
                "progress": 0.0,
            }

        goal = self._current_goal
        plan = goal.plan
        current_phase = plan.current_phase
        current_step = current_phase.current_step if current_phase else None

        return {
            "goal": {
                "id": goal.id,
                "title": goal.title,
                "status": goal.status.value,
            },
            "phase": {
                "id": current_phase.id,
                "name": current_phase.name,
                "progress": current_phase.progress,
            } if current_phase else None,
            "step": {
                "id": current_step.id,
                "name": current_step.name,
                "status": current_step.status.value,
            } if current_step else None,
            "progress": plan.progress,
            "completed_steps": plan.completed_steps,
            "total_steps": plan.total_steps,
        }
