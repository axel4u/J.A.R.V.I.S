import json
import pytest

from app.agents import executor
from app.core.execution_coordinator import ExecutionCoordinator
from app.core.task_planner import Task, TaskPlan


@pytest.mark.asyncio
async def test_specialist_receives_dependency_results(monkeypatch):
    calls = []

    class Provider:
        async def generate(self, instructions, messages):
            calls.append((instructions, json.loads(messages[0]["content"])))
            return "verified mock output"

    def select(requested, local_only):
        assert requested == "ollama"
        assert local_only is True
        return Provider()

    monkeypatch.setattr(executor, "select_provider", select)
    coordinator = ExecutionCoordinator(executor.build_agent_handlers("ollama", True))
    plan = TaskPlan("plan", "Study and summarize", [
        Task("first", "Study", "academic"),
        Task("second", "Summarize", "executive", dependencies=["first"]),
    ])
    report = await coordinator.run(plan)
    assert report.completed == ["first", "second"]
    assert calls[1][1]["dependency_results"] == {"first": "verified mock output"}
    assert "Executive Agent" in calls[1][0]


@pytest.mark.asyncio
async def test_approval_blocks_model_call(monkeypatch):
    def select(*args):
        pytest.fail("Provider must not be called before approval")

    monkeypatch.setattr(executor, "select_provider", select)
    coordinator = ExecutionCoordinator(executor.build_agent_handlers())
    plan = TaskPlan("plan", "Send email", [
        Task("first", "Send email", "communication", requires_approval=True),
    ])
    report = await coordinator.run(plan)
    assert report.waiting_approval == ["first"]
