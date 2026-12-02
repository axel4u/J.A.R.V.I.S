
from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from typing import Any, Callable

from app.core.task_planner import Task, TaskPlan, TaskStatus


@dataclass
class ExecutionReport:
    plan_id: str
    total_tasks: int
    completed: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    waiting_approval: list[str] = field(default_factory=list)
    cancelled: list[str] = field(default_factory=list)
    pending: list[str] = field(default_factory=list)
    execution_batches: list[list[str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "total_tasks": self.total_tasks,
            "completed": self.completed,
            "failed": self.failed,
            "waiting_approval": self.waiting_approval,
            "cancelled": self.cancelled,
            "pending": self.pending,
            "execution_batches": self.execution_batches,
        }


AgentHandler = Callable[[Task], Any]


async def _simulated_agent(task: Task) -> str:
    """Safe placeholder: does not perform external actions."""
    await asyncio.sleep(0)
    return (
        f"SIMULATED: {task.agent} agent processed "
        f"task '{task.description}'."
    )


class ExecutionCoordinator:
    def __init__(
        self,
        handlers: dict[str, AgentHandler] | None = None,
        max_concurrency: int = 3,
        on_task_state: Callable[[Task], Any] | None = None,
    ) -> None:
        if max_concurrency < 1:
            raise ValueError("max_concurrency must be at least 1")

        self.handlers = handlers or {}
        self.simulation_mode = handlers is None
        self.max_concurrency = max_concurrency
        self.on_task_state = on_task_state

    async def _notify(self, task: Task) -> None:
        if self.on_task_state is not None:
            result = self.on_task_state(task)
            if inspect.isawaitable(result):
                await result

    async def _execute_one(
        self,
        task: Task,
        semaphore: asyncio.Semaphore,
    ) -> None:
        async with semaphore:
            task.status = TaskStatus.RUNNING
            await self._notify(task)

            try:
                handler = self.handlers.get(task.agent)
                if handler is None:
                    if not self.simulation_mode:
                        raise RuntimeError(f"No handler registered for agent {task.agent}")
                    handler = _simulated_agent
                if inspect.iscoroutinefunction(handler):
                    result = await handler(task)
                else:
                    result = await asyncio.to_thread(handler, task)

                    if inspect.isawaitable(result):
                        result = await result

                task.result = result
                task.error = None
                task.status = TaskStatus.COMPLETED

            except Exception as exc:
                task.error = str(exc)
                task.status = TaskStatus.FAILED

            await self._notify(task)

    async def run(
        self,
        plan: TaskPlan,
        approved_task_ids: set[str] | None = None,
    ) -> ExecutionReport:
        approved = set(approved_task_ids or set())

        plan.validate()

        tasks = {task.task_id: task for task in plan.tasks}

        unknown_ids = approved - set(tasks)
        if unknown_ids:
            raise ValueError(
                f"Unknown approval task IDs: {sorted(unknown_ids)}"
            )

        semaphore = asyncio.Semaphore(self.max_concurrency)
        execution_batches: list[list[str]] = []

        while True:
            cancelled_this_pass = False
            # Cancel tasks whose dependencies have failed or been cancelled.
            for task in plan.tasks:
                if task.status not in {
                    TaskStatus.PENDING,
                    TaskStatus.READY,
                    TaskStatus.WAITING_APPROVAL,
                }:
                    continue

                dependencies = [
                    tasks[dependency_id]
                    for dependency_id in task.dependencies
                ]

                if any(
                    dependency.status
                    in {TaskStatus.FAILED, TaskStatus.CANCELLED}
                    for dependency in dependencies
                ):
                    cancelled_this_pass = True
                    task.status = TaskStatus.CANCELLED
                    task.error = "A required dependency failed or was cancelled."
                    await self._notify(task)

            # Find tasks whose dependencies are all complete.
            runnable: list[Task] = []

            for task in plan.tasks:
                if task.status not in {
                    TaskStatus.PENDING,
                    TaskStatus.READY,
                    TaskStatus.WAITING_APPROVAL,
                }:
                    continue

                dependencies = [
                    tasks[dependency_id]
                    for dependency_id in task.dependencies
                ]

                if not all(
                    dependency.status == TaskStatus.COMPLETED
                    for dependency in dependencies
                ):
                    continue

                if (
                    task.requires_approval
                    and task.task_id not in approved
                ):
                    if task.status != TaskStatus.WAITING_APPROVAL:
                        task.status = TaskStatus.WAITING_APPROVAL
                        await self._notify(task)
                    continue

                task.dependency_results = {
                    dependency.task_id: dependency.result or ""
                    for dependency in dependencies
                }
                task.status = TaskStatus.READY
                runnable.append(task)

            if not runnable:
                if cancelled_this_pass:
                    continue
                break

            runnable.sort(
                key=lambda task: (-task.priority, task.task_id)
            )

            batch_ids = [task.task_id for task in runnable]
            execution_batches.append(batch_ids)

            await asyncio.gather(
                *[
                    self._execute_one(task, semaphore)
                    for task in runnable
                ]
            )

        completed = [
            task.task_id
            for task in plan.tasks
            if task.status == TaskStatus.COMPLETED
        ]

        failed = [
            task.task_id
            for task in plan.tasks
            if task.status == TaskStatus.FAILED
        ]

        waiting_approval = [
            task.task_id
            for task in plan.tasks
            if task.status == TaskStatus.WAITING_APPROVAL
        ]

        cancelled = [
            task.task_id
            for task in plan.tasks
            if task.status == TaskStatus.CANCELLED
        ]

        pending = [
            task.task_id
            for task in plan.tasks
            if task.status in {TaskStatus.PENDING, TaskStatus.READY}
        ]

        return ExecutionReport(
            plan_id=plan.plan_id,
            total_tasks=len(plan.tasks),
            completed=completed,
            failed=failed,
            waiting_approval=waiting_approval,
            cancelled=cancelled,
            pending=pending,
            execution_batches=execution_batches,
        )
