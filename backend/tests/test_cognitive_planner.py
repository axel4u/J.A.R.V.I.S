import json
import pytest
from app.core.cognitive_planner import validate_proposal, propose_plan


def task(**changes):
    return {"task_id": "a", "description": "Draft a study plan",
            "agent": "academic", **changes}


def plan(*tasks):
    return json.dumps({"tasks": tasks})


def test_valid_plan():
    result = validate_proposal(plan(task(), task(task_id="b", dependencies=["a"])), "Study")
    assert result.execution_batches() == [["a"], ["b"]]


@pytest.mark.parametrize("tasks", [
    [task(agent="unknown")],
    [task(dependencies=["missing"])],
    [task(), task()],
    [task(dependencies=["b"]), task(task_id="b", dependencies=["a"])],
    [task(requires_approval=False)],
    [],
    [task(task_id=f"t{i}") for i in range(13)],
])
def test_invalid_plans(tasks):
    with pytest.raises(ValueError):
        validate_proposal(plan(*tasks), "Study")


def test_original_request_approval_cannot_be_removed():
    result = validate_proposal(plan(task()), "Send an email")
    assert result.tasks[0].requires_approval


@pytest.mark.asyncio
async def test_model_planner_respects_local_only(monkeypatch):
    from app.core import cognitive_planner
    class Provider:
        async def generate(self, instructions, messages):
            return plan(task())
    def select(requested, local_only):
        assert requested == "ollama" and local_only
        return Provider()
    monkeypatch.setattr(cognitive_planner, "select_provider", select)
    result = await propose_plan("Study", "ollama", True)
    assert result.tasks[0].agent == "academic"
