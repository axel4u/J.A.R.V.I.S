
import pytest

from app.core.decomposer import decompose_request


def test_decomposes_multi_step_request():
    request = (
        "Research five companies hiring software engineers, "
        "compare their requirements, "
        "tailor my resume, "
        "and prepare application emails."
    )

    plan = decompose_request(request)

    assert len(plan.tasks) == 4

    assert "Research five companies" in plan.tasks[0].description
    assert "compare their requirements" in plan.tasks[1].description
    assert "tailor my resume" in plan.tasks[2].description
    assert "prepare application emails" in plan.tasks[3].description



def test_assigns_specialist_agents():
    request = (
        "Research five companies, "
        "compare their requirements, "
        "tailor my resume, "
        "and prepare application emails."
    )

    plan = decompose_request(request)

    valid_agents = {
        "executive",
        "developer",
        "research",
        "communication",
        "academic",
        "monitoring",
    }

    assert plan.tasks[0].agent == "research"
    assert plan.tasks[1].agent == "research"
    assert plan.tasks[3].agent == "communication"

    for task in plan.tasks:
        assert task.agent in valid_agents



def test_creates_parallel_tasks_after_comparison():
    request = (
        "Research companies, "
        "compare requirements, "
        "tailor my resume, "
        "and prepare application emails."
    )

    plan = decompose_request(request)

    assert plan.execution_batches() == [
        ["task-001"],
        ["task-002"],
        ["task-003", "task-004"],
    ]


def test_simple_request_creates_one_task():
    plan = decompose_request("Build a React dashboard")

    assert len(plan.tasks) == 1
    assert plan.tasks[0].description == "Build a React dashboard"


def test_question_without_action_verb_creates_one_task():
    plan = decompose_request("What is LangGraph?")

    assert len(plan.tasks) == 1
    assert plan.tasks[0].description == "What is LangGraph?"


def test_send_action_requires_approval():
    plan = decompose_request("Send the application email")

    assert len(plan.tasks) == 1
    assert plan.tasks[0].requires_approval is True


def test_drafting_email_does_not_require_approval():
    plan = decompose_request("Draft an application email")

    assert plan.tasks[0].requires_approval is False


def test_empty_request_is_rejected():
    with pytest.raises(ValueError, match="cannot be empty"):
        decompose_request("")


def test_plan_preserves_original_request():
    request = "Build a dashboard and test it."

    plan = decompose_request(request)

    assert plan.user_request == request
