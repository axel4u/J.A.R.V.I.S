"""Automatic routing never authorizes external execution."""
from app.core.workflow import analyze_request
from app.core.task_service import _requires_approval


def choose_mode(message: str) -> dict:
    state = analyze_request(message)
    if _requires_approval(message, False) or state["intent"] == "action_request":
        mode = "chat"  # Existing orchestrator handles approval requests.
    elif state["clarification_required"]:
        mode = "clarify"
    elif state["intent"] in {"planning", "research", "creation", "troubleshooting"}:
        mode = "reason"
    else:
        mode = "chat"
    return {"mode": mode, "intent": state["intent"],
            "language": state["detected_language"]}
