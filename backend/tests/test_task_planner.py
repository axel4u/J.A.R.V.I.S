
import pytest

from app.core.task_planner import (
    Task,
    TaskPlan,
    TaskStatus,
)


def create_sample_plan():
    return TaskPlan(
        plan_id="plan-001",
        user_request="Research companies and prepare applications.",
        tasks=[
            Task(
                task_id="task-1",
                description="Research companies",
                agent="research",
                priority=5,
            ),
            Task(
                task_id="task-2",
                description="Compare job requirements",
                agent="research",
                dependencies=["task-1"],
                priority=4,
            ),
            Task(
                task_id="task-3",
                description="Prepare resume",
                agent="developer",
                dependencies=["task-2"],
                priority=3,
            ),
            Task(
                task_id="task-4",
                description="Draft application emails",
                agent="communication",
                dependencies=["task-2"],
                priority=4,
            ),
        ],
    )


def test_task_plan_creation():
    plan = create_sample_plan()

    assert len(plan.tasks) == 4
    assert plan.plan_id == "plan-001"


def test_execution_batches_respect_dependencies():
    plan = create_sample_plan()

    assert plan.execution_batches() == [
        ["task-1"],
        ["task-2"],
        ["task-4", "task-3"],
    ]


def test_unknown_dependency_is_rejected():
    with pytest.raises(ValueError, match="unknown dependency"):
        TaskPlan(
            plan_id="plan-002",
            user_request="Test request",
            tasks=[
                Task(
                    task_id="task-1",
                    description="Research",
                    agent="research",
                    dependencies=["missing-task"],
                )
            ],
        )


def test_circular_dependencies_are_rejected():
    with pytest.raises(ValueError, match="Circular"):
        TaskPlan(
            plan_id="plan-003",
            user_request="Test request",
            tasks=[
                Task(
                    task_id="task-1",
                    description="Task one",
                    agent="research",
                    dependencies=["task-2"],
                ),
                Task(
                    task_id="task-2",
                    description="Task two",
                    agent="developer",
                    dependencies=["task-1"],
                ),
            ],
        )


def test_duplicate_task_ids_are_rejected():
    with pytest.raises(ValueError, match="Duplicate"):
        TaskPlan(
            plan_id="plan-004",
            user_request="Test request",
            tasks=[
                Task("task-1", "First task", "research"),
                Task("task-1", "Second task", "developer"),
            ],
        )


def test_invalid_priority_is_rejected():
    with pytest.raises(ValueError, match="Priority"):
        Task(
            task_id="task-1",
            description="Test task",
            agent="research",
            priority=8,
        )


def test_task_lookup():
    plan = create_sample_plan()

    task = plan.get_task("task-2")

    assert task is not None
    assert task.agent == "research"


def test_task_status_and_approval_summary():
    plan = create_sample_plan()

    plan.tasks[0].status = TaskStatus.COMPLETED
    plan.tasks[3].requires_approval = True

    summary = plan.summary()

    assert summary["total_tasks"] == 4
    assert summary["completed"] == 1
    assert summary["approval_required"] == 1
