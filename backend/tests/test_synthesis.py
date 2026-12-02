from app.core.synthesis import synthesize
from app.core.task_planner import Task, TaskPlan, TaskStatus

def test_synthesis_preserves_status():
    plan = TaskPlan("p", "request", [
        Task("a", "Explain", "academic", status=TaskStatus.COMPLETED, result="Explanation"),
        Task("b", "Send email", "communication", status=TaskStatus.WAITING_APPROVAL),
        Task("c", "Review", "developer", status=TaskStatus.FAILED, result="Do not show"),
    ])
    reply = synthesize(plan)
    assert "Explanation" in reply
    assert "Blocked pending approval" in reply
    assert "failed" in reply
    assert "Do not show" not in reply
    assert "no external actions performed" in reply

def test_synthesis_bounds_result():
    plan = TaskPlan("p", "request", [Task("a", "Explain", "academic",
                    status=TaskStatus.COMPLETED, result="x"*5000)])
    assert "x"*4001 not in synthesize(plan)
