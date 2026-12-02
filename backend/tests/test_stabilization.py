import pytest
from app.core.execution_coordinator import ExecutionCoordinator
from app.core.task_planner import Task, TaskPlan


@pytest.mark.asyncio
async def test_failure_cancels_reverse_order_dependency_chain():
    async def fail(task):
        raise RuntimeError("test failure")

    plan = TaskPlan("p", "test", [
        Task("c", "third", "executive", dependencies=["b"]),
        Task("b", "second", "executive", dependencies=["a"]),
        Task("a", "first", "executive"),
    ])
    report = await ExecutionCoordinator({"executive": fail}).run(plan)
    assert report.failed == ["a"]
    assert set(report.cancelled) == {"b", "c"}
    assert not report.pending


@pytest.mark.asyncio
async def test_explicit_empty_handlers_never_simulate():
    plan = TaskPlan("p", "test", [Task("a", "first", "executive")])
    report = await ExecutionCoordinator({}).run(plan)
    assert report.failed == ["a"]
    assert plan.tasks[0].result is None
