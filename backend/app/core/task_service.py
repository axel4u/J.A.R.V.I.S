from __future__ import annotations

import re
from typing import Any

from app.core.approvals import approval_store
from app.core.database import db
from app.core.decomposer import decompose_request
from app.core.execution_coordinator import ExecutionCoordinator
from app.core.task_planner import Task, TaskPlan, TaskStatus


SIDE_EFFECT_PATTERN = re.compile(
    r"\b("
    r"send|delete|remove|publish|post|push|deploy|"
    r"purchase|buy|book|cancel|modify|edit|overwrite|"
    r"transfer|submit"
    r")\b"
    r"|"
    r"\b("
    r"pathao|pathiye\s+dao|send\s+koro|delete\s+koro|"
    r"remove\s+koro|publish\s+koro|post\s+koro|"
    r"push\s+koro|deploy\s+koro|buy\s+koro|"
    r"kine\s+nao|book\s+koro|cancel\s+koro|"
    r"edit\s+koro|modify\s+koro|transfer\s+koro|"
    r"submit\s+koro|bhejo|bhej\s+do|mita\s+do|"
    r"hata\s+do|kharido|badal\s+do"
    r")\b"
    r"|"
    r"(পাঠাও|পাঠিয়ে দাও|মুছে দাও|ডিলিট করো|"
    r"সরিয়ে দাও|প্রকাশ করো|পোস্ট করো|বুক করো|"
    r"বাতিল করো|কিনে নাও|জমা দাও|"
    r"भेजो|भेज दो|मिटा दो|हटा दो|डिलीट करो|"
    r"प्रकाशित करो|पोस्ट करो|बुक करो|रद्द करो|"
    r"खरीदो|बदल दो|जमा करो)",
    re.IGNORECASE,
)


def _requires_approval(
    description: str,
    existing_flag: bool,
) -> bool:
    return existing_flag or bool(
        SIDE_EFFECT_PATTERN.search(description)
    )


def _determine_plan_status(report) -> str:
    if report.failed:
        return "failed"

    if report.waiting_approval:
        return "waiting_approval"

    if report.pending:
        return "pending"

    if report.cancelled:
        return "cancelled"

    return "completed"


class TaskService:

    def __init__(
        self,
        coordinator: ExecutionCoordinator | None = None,
    ) -> None:
        self.coordinator = coordinator or ExecutionCoordinator()

    async def prepare_and_simulate(
        self,
        message: str,
    ) -> dict[str, Any]:
        """Persist a task plan and simulate only safe tasks."""

        if not isinstance(message, str) or not message.strip():
            raise ValueError("Message cannot be empty")

        plan: TaskPlan = decompose_request(message)
        plan.validate()

        db.save_task_plan(
            plan_id=plan.plan_id,
            user_request=plan.user_request,
            status="running",
        )

        approval_records: list[dict[str, Any]] = []

        for task in plan.tasks:
            task.requires_approval = _requires_approval(
                task.description,
                task.requires_approval,
            )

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

            if task.requires_approval:
                approval = approval_store.create(
                    action="review_task",
                    description=task.description,
                    agent=task.agent,
                    plan_id=plan.plan_id,
                    task_id=task.task_id,
                )

                approval_records.append({
                    "task_id": task.task_id,
                    "approval": approval,
                })

        report = await self.coordinator.run(plan)

        for task in plan.tasks:
            db.update_task(
                task_id=task.task_id,
                plan_id=plan.plan_id,
                status=task.status.value,
                result=task.result,
                error=task.error,
            )

        plan_status = _determine_plan_status(report)

        db.update_plan_status(
            plan.plan_id,
            plan_status,
        )

        return {
            "plan": {
                "plan_id": plan.plan_id,
                "user_request": plan.user_request,
                "status": plan_status,
                "tasks": [
                    {
                        "task_id": task.task_id,
                        "description": task.description,
                        "agent": task.agent,
                        "dependencies": task.dependencies,
                        "requires_approval": task.requires_approval,
                        "status": task.status.value,
                        "result": task.result,
                        "error": task.error,
                    }
                    for task in plan.tasks
                ],
            },
            "execution": report.to_dict(),
            "approvals": approval_records,
            "mode": "simulation_only",
        }

    async def resume_approved_task(
        self,
        approval_id: str,
    ) -> dict[str, Any]:
        """
        Resume a task only after validating its persisted approval.

        This method still uses simulation-only execution.
        """

        # 1. Retrieve the actual persisted approval.
        approval = approval_store.get(approval_id)

        if approval is None:
            raise LookupError("Approval not found")

        if approval["status"] != "approved":
            raise ValueError(
                "Task cannot resume: approval is not approved"
            )

        # 2. Only task approvals created by TaskService are resumable here.
        if (
            approval["action"] != "review_task"
            or not approval.get("plan_id")
            or not approval.get("task_id")
        ):
            raise ValueError(
                "This approval is not linked to a resumable task"
            )

        plan_id = approval["plan_id"]
        approved_task_id = approval["task_id"]

        # 3. Load the persisted plan and its tasks.
        stored_plan = db.get_task_plan(plan_id)

        if stored_plan is None:
            raise LookupError("Associated task plan not found")

        # 4. Reconstruct the plan using persisted task state.
        tasks: list[Task] = []

        for row in stored_plan["tasks"]:
            tasks.append(
                Task(
                    task_id=row["task_id"],
                    description=row["description"],
                    agent=row["agent"],
                    dependencies=row["dependencies"],
                    priority=row["priority"],
                    status=TaskStatus(row["status"]),
                    requires_approval=row["requires_approval"],
                    result=row["result"],
                    error=row["error"],
                )
            )

        plan = TaskPlan(
            plan_id=stored_plan["plan_id"],
            user_request=stored_plan["user_request"],
            tasks=tasks,
        )

        plan.validate()

        task = plan.get_task(approved_task_id)

        if task is None:
            raise ValueError(
                "Approval does not reference a task in this plan"
            )

        # 5. Verify that this task really requires approval.
        if not task.requires_approval:
            raise ValueError(
                "The linked task does not require approval"
            )

        # 6. Make repeated resume requests idempotent.
        if task.status == TaskStatus.COMPLETED:
            return {
                "plan_id": plan_id,
                "task_id": approved_task_id,
                "task_status": task.status.value,
                "execution": "already_completed",
                "message": "This task has already been completed.",
                "mode": "simulation_only",
            }

        if task.status != TaskStatus.WAITING_APPROVAL:
            raise ValueError(
                f"Task cannot resume from status '{task.status.value}'"
            )

        # 7. Check dependencies before allowing execution.
        task_map = {
            item.task_id: item
            for item in plan.tasks
        }

        for dependency_id in task.dependencies:
            dependency = task_map[dependency_id]

            if dependency.status != TaskStatus.COMPLETED:
                raise ValueError(
                    f"Dependency '{dependency_id}' is not completed"
                )

        # 8. Only the server-verified task ID is approved here.
        if not db.claim_simulation_resume(
            plan_id, stored_plan["status"], approval_id, approved_task_id
        ):
            raise ValueError("Plan changed or another resume is in progress")

        try:
            report = await self.coordinator.run(
                plan,
                approved_task_ids={approved_task_id},
            )
        except BaseException:
            db.update_plan_status(plan_id, "failed")
            raise

        # 9. Persist the updated state of every task.
        for item in plan.tasks:
            db.update_task(
                task_id=item.task_id,
                plan_id=plan_id,
                status=item.status.value,
                result=item.result,
                error=item.error,
            )

        plan_status = _determine_plan_status(report)

        db.update_plan_status(
            plan_id,
            plan_status,
        )

        return {
            "plan_id": plan_id,
            "task_id": approved_task_id,
            "plan_status": plan_status,
            "task_status": task.status.value,
            "execution": report.to_dict(),
            "mode": "simulation_only",
            "message": (
                "Approved task resumed using simulation-only execution."
            ),
        }


task_service = TaskService()