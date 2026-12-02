
import pytest

from app.core.database import db
from app.core.approvals import approval_store
from app.core.task_service import task_service


@pytest.mark.asyncio
async def test_task_plan_is_persisted():
    result = await task_service.prepare_and_simulate(
        "Research three software companies"
    )

    plan_id = result["plan"]["plan_id"]
    stored = db.get_task_plan(plan_id)

    assert stored is not None
    assert stored["user_request"] == "Research three software companies"
    assert len(stored["tasks"]) > 0


@pytest.mark.asyncio
async def test_task_status_is_persisted():
    result = await task_service.prepare_and_simulate(
        "Research three software companies"
    )

    stored = db.get_task_plan(result["plan"]["plan_id"])

    assert stored is not None
    assert all(
        task["status"] == "completed"
        for task in stored["tasks"]
    )


@pytest.mark.asyncio
async def test_approval_is_linked_to_task_and_plan():
    result = await task_service.prepare_and_simulate(
        "Send an email to the recruiter"
    )

    approval = result["approvals"][0]["approval"]
    stored = approval_store.get(approval["id"])

    assert stored is not None
    assert stored["plan_id"] == result["plan"]["plan_id"]
    assert stored["task_id"] == approval["task_id"]


@pytest.mark.asyncio
async def test_task_can_be_retrieved_individually():
    result = await task_service.prepare_and_simulate(
        "Send an email to the recruiter"
    )

    task_id = result["approvals"][0]["task_id"]
    plan_id = result["plan"]["plan_id"]

    stored = db.get_task(task_id, plan_id)

    assert stored is not None
    assert stored["requires_approval"] is True
    assert stored["status"] == "waiting_approval"


def test_old_approval_creation_signature_still_works():
    approval = approval_store.create(
        action="test",
        description="Compatibility test",
        agent="executive",
    )

    assert approval["plan_id"] is None
    assert approval["task_id"] is None
