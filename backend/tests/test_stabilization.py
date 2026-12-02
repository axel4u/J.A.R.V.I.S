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


def test_offline_recovery_preserves_completed_tasks(tmp_path, monkeypatch):
    from app.config import get_settings
    from app.core.database import Database
    monkeypatch.setattr(get_settings(), "database_path", str(tmp_path / "recovery.db"))
    database = Database()
    database.save_task_plan("p", "test", "running")
    for task_id, status in [("a", "completed"), ("b", "running")]:
        database.save_task({"plan_id": "p", "task_id": task_id,
                            "description": "test", "agent": "executive",
                            "status": status})
    assert database.recover_interrupted_plans() == 1
    plan = database.get_task_plan("p")
    assert plan["status"] == "failed"
    assert {t["task_id"]: t["status"] for t in plan["tasks"]} == {
        "a": "completed", "b": "failed"
    }
    assert database.recover_interrupted_plans() == 0
