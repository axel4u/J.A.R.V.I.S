
import asyncio

import pytest

from app.core.execution_coordinator import ExecutionCoordinator
from app.core.task_planner import Task, TaskPlan, TaskStatus


def make_plan(*tasks: Task) -> TaskPlan:
    return TaskPlan(
        plan_id="test-plan",
        user_request="Test execution coordinator",
        tasks=list(tasks),
    )


@pytest.mark.asyncio
async def test_independent_tasks_execute():
    plan = make_plan(
        Task("task-1", "First task", "developer"),
        Task("task-2", "Second task", "research"),
    )

    coordinator = ExecutionCoordinator()
    report = await coordinator.run(plan)

    assert len(report.completed) == 2
    assert report.failed == []
    assert report.waiting_approval == []
    assert report.pending == []


@pytest.mark.asyncio
async def test_dependency_ordering():
    execution_order = []

    async def handler(task):
        execution_order.append(task.task_id)
        return f"Completed {task.task_id}"

    plan = make_plan(
        Task("task-1", "First task", "developer"),
        Task(
            "task-2",
            "Second task",
            "developer",
            dependencies=["task-1"],
        ),
    )

    coordinator = ExecutionCoordinator(
        handlers={"developer": handler}
    )

    report = await coordinator.run(plan)

    assert execution_order == ["task-1", "task-2"]
    assert len(report.completed) == 2
    assert report.execution_batches == [
        ["task-1"],
        ["task-2"],
    ]


@pytest.mark.asyncio
async def test_approval_blocks_task():
    plan = make_plan(
        Task(
            "task-1",
            "Send an email",
            "communication",
            requires_approval=True,
        )
    )

    coordinator = ExecutionCoordinator()
    report = await coordinator.run(plan)

    assert report.completed == []
    assert report.waiting_approval == ["task-1"]
    assert report.failed == []


@pytest.mark.asyncio
async def test_approved_task_can_be_resumed():
    execution_count = 0

    async def handler(task):
        nonlocal execution_count
        execution_count += 1
        return "Approved action completed"

    plan = make_plan(
        Task(
            "task-1",
            "Send an email",
            "communication",
            requires_approval=True,
        )
    )

    coordinator = ExecutionCoordinator(
        handlers={"communication": handler}
    )

    first_report = await coordinator.run(plan)

    assert first_report.waiting_approval == ["task-1"]
    assert execution_count == 0

    second_report = await coordinator.run(
        plan,
        approved_task_ids={"task-1"},
    )

    assert second_report.completed == ["task-1"]
    assert second_report.waiting_approval == []
    assert execution_count == 1


@pytest.mark.asyncio
async def test_failed_task_cancels_dependent_task():
    async def failing_handler(task):
        raise RuntimeError("Simulated agent failure")

    plan = make_plan(
        Task("task-1", "First task", "developer"),
        Task(
            "task-2",
            "Dependent task",
            "research",
            dependencies=["task-1"],
        ),
    )

    coordinator = ExecutionCoordinator(
        handlers={"developer": failing_handler}
    )

    report = await coordinator.run(plan)

    assert report.failed == ["task-1"]
    assert report.cancelled == ["task-2"]
    assert report.completed == []


@pytest.mark.asyncio
async def test_unknown_approval_id_is_rejected():
    plan = make_plan(
        Task("task-1", "Normal task", "developer")
    )

    coordinator = ExecutionCoordinator()

    with pytest.raises(ValueError, match="Unknown approval task IDs"):
        await coordinator.run(
            plan,
            approved_task_ids={"unknown-task"},
        )


@pytest.mark.asyncio
async def test_concurrency_limit():
    active_tasks = 0
    peak_concurrency = 0

    async def handler(task):
        nonlocal active_tasks, peak_concurrency

        active_tasks += 1
        peak_concurrency = max(
            peak_concurrency,
            active_tasks,
        )

        try:
            await asyncio.sleep(0.03)
            return "Completed"
        finally:
            active_tasks -= 1

    plan = make_plan(
        Task("task-1", "Task one", "developer"),
        Task("task-2", "Task two", "developer"),
        Task("task-3", "Task three", "developer"),
        Task("task-4", "Task four", "developer"),
    )

    coordinator = ExecutionCoordinator(
        handlers={"developer": handler},
        max_concurrency=2,
    )

    report = await coordinator.run(plan)

    assert len(report.completed) == 4
    assert peak_concurrency == 2
    assert peak_concurrency <= 2


def test_invalid_concurrency_rejected():
    with pytest.raises(
        ValueError,
        match="max_concurrency must be at least 1",
    ):
        ExecutionCoordinator(max_concurrency=0)
