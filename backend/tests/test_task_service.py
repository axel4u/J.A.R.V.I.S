from uuid import uuid4
import pytest

from app.core.task_service import TaskService
from app.core.execution_coordinator import ExecutionCoordinator
from app.core.task_planner import TaskStatus, Task
from app.core.approvals import approval_store
from app.core.database import db
from app.core.task_planner import TaskPlan


def _persist_approval_test_plan(
    tasks: list[Task],
) -> tuple[str, str]:
    """Create a persisted plan and a linked approval for its last task."""

    plan_id = str(uuid4())

    plan = TaskPlan(
        plan_id=plan_id,
        user_request="Approval recovery test",
        tasks=tasks,
    )

    db.save_task_plan(
        plan_id=plan.plan_id,
        user_request=plan.user_request,
        status="waiting_approval",
    )

    for task in plan.tasks:
        db.save_task({
            "task_id": task.task_id,
            "plan_id": plan.plan_id,
            "description": task.description,
            "agent": task.agent,
            "dependencies": task.dependencies,
            "priority": task.priority,
            "status": task.status.value,
            "requires_approval": task.requires_approval,
            "result": task.result,
            "error": task.error,
        })

    target = plan.tasks[-1]

    approval = approval_store.create(
        action="review_task",
        description=target.description,
        agent=target.agent,
        plan_id=plan.plan_id,
        task_id=target.task_id,
    )

    return plan_id, approval["id"]


@pytest.mark.asyncio
async def test_pending_approval_cannot_resume():
    service = TaskService()

    result = await service.prepare_and_simulate(
        "Send an email to the recruiter"
    )

    approval_id = result["approvals"][0]["approval"]["id"]

    with pytest.raises(ValueError, match="not approved"):
        await service.resume_approved_task(approval_id)


@pytest.mark.asyncio
async def test_rejected_approval_cannot_resume():
    service = TaskService()

    result = await service.prepare_and_simulate(
        "Send an email to the recruiter"
    )

    approval_id = result["approvals"][0]["approval"]["id"]

    decision = approval_store.decide(
        approval_id,
        "reject",
        "Do not send this email",
    )

    assert decision["status"] == "rejected"

    with pytest.raises(ValueError, match="not approved"):
        await service.resume_approved_task(approval_id)


@pytest.mark.asyncio
async def test_approved_task_can_resume():
    service = TaskService()

    result = await service.prepare_and_simulate(
        "Send an email to the recruiter"
    )

    approval_id = result["approvals"][0]["approval"]["id"]

    decision = approval_store.decide(
        approval_id,
        "approve",
        "Approved for simulation",
    )

    assert decision["status"] == "approved"

    resumed = await service.resume_approved_task(approval_id)

    assert resumed["task_status"] == "completed"
    assert resumed["mode"] == "simulation_only"
    assert resumed["execution"]["completed"] == ["task-001"]


@pytest.mark.asyncio
async def test_repeated_resume_does_not_execute_completed_task_again():
    service = TaskService()

    result = await service.prepare_and_simulate(
        "Send an email to the recruiter"
    )

    approval_id = result["approvals"][0]["approval"]["id"]

    approval_store.decide(
        approval_id,
        "approve",
        "Approved for simulation",
    )

    first = await service.resume_approved_task(approval_id)
    second = await service.resume_approved_task(approval_id)

    assert first["task_status"] == "completed"
    assert second["execution"] == "already_completed"
    assert second["task_status"] == "completed"


@pytest.mark.asyncio
async def test_task_cannot_resume_when_dependency_is_incomplete():
    service = TaskService()

    dependency = Task(
        task_id="task-001",
        description="Research the recruiter",
        agent="research",
        status=TaskStatus.PENDING,
    )

    approved_task = Task(
        task_id="task-002",
        description="Send an email to the recruiter",
        agent="communication",
        dependencies=["task-001"],
        status=TaskStatus.WAITING_APPROVAL,
        requires_approval=True,
    )

    _, approval_id = _persist_approval_test_plan([
        dependency,
        approved_task,
    ])

    approval_store.decide(
        approval_id,
        "approve",
        "Approved",
    )

    with pytest.raises(ValueError, match="not completed"):
        await service.resume_approved_task(approval_id)


@pytest.mark.asyncio
async def test_approval_linked_to_unknown_task_cannot_resume():
    service = TaskService()

    task = Task(
        task_id="task-001",
        description="Send an email to the recruiter",
        agent="communication",
        status=TaskStatus.WAITING_APPROVAL,
        requires_approval=True,
    )

    plan_id, _ = _persist_approval_test_plan([task])

    # Deliberately create an approval referencing a task
    # that does not exist in this plan.
    invalid_approval = approval_store.create(
        action="review_task",
        description=task.description,
        agent=task.agent,
        plan_id=plan_id,
        task_id="task-999",
    )

    approval_store.decide(
        invalid_approval["id"],
        "approve",
        "Approved",
    )

    with pytest.raises(ValueError, match="does not reference a task"):
        await service.resume_approved_task(invalid_approval["id"])

@pytest.mark.asyncio
async def test_concurrent_resume_claim():
    import asyncio
    entered = asyncio.Event()
    release = asyncio.Event()
    calls = []

    async def handler(task):
        calls.append(task.task_id)
        entered.set()
        await release.wait()
        return "SIMULATED"

    service = TaskService(ExecutionCoordinator({"communication": handler}))
    result = await service.prepare_and_simulate("Send an email to the recruiter")
    approval_id = result["approvals"][0]["approval"]["id"]
    approval_store.decide(approval_id, "approve", "Simulation only")
    first = asyncio.create_task(service.resume_approved_task(approval_id))
    try:
        await asyncio.wait_for(entered.wait(), timeout=2)
        with pytest.raises(ValueError, match="another resume"):
            await service.resume_approved_task(approval_id)
    finally:
        release.set()
        await asyncio.wait_for(first, timeout=2)
    assert len(calls) == 1
