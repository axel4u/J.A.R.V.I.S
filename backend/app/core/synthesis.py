"""Combine agent outputs without inventing successful execution."""
from app.core.task_planner import TaskStatus

def synthesize(plan):
    sections = []
    for task in plan.tasks:
        heading = f"[{task.agent}] {task.description} — {task.status.value}"
        if task.status == TaskStatus.COMPLETED:
            body = (task.result or "No result returned.")[:4000]
        elif task.status == TaskStatus.WAITING_APPROVAL:
            body = "Blocked pending approval; no action performed."
        else:
            body = "Task did not complete."
        sections.append(heading + "\n" + body)
    return "\n\n".join(sections) + "\n\nReasoning only; no external actions performed."
