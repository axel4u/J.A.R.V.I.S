from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.agents.registry import list_agents
from app.core.orchestrator import orchestrator
from app.core.approvals import approval_store
from app.core.task_service import task_service
from app.providers.router import provider_status
from app.core.workflow import LANGGRAPH_ENABLED


router = APIRouter(prefix="/api/v1")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = None
    provider: str | None = Field(
        default=None,
        pattern="^(auto|openai|ollama)$",
    )
    local_only: bool = False
    response_language: str = Field(
        default="auto",
        pattern="^(auto|english|hindi|bengali)$",
    )


class ApprovalDecision(BaseModel):
    decision: str = Field(
        pattern="^(approve|reject)$",
    )
    note: str | None = Field(
        default=None,
        max_length=1000,
    )


@router.get("/agents")
async def agents():
    return {
        "agents": list_agents(),
        "workflow_engine": (
            "LangGraph"
            if LANGGRAPH_ENABLED
            else "deterministic_fallback"
        ),
    }


@router.get("/providers")
async def providers():
    return await provider_status()


@router.post("/chat")
async def chat(body: ChatRequest):
    try:
        return await orchestrator.handle(
            message=body.message,
            conversation_id=body.conversation_id,
            requested_provider=body.provider,
            local_only=body.local_only,
            response_language=body.response_language,
        )
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail=str(exc),
        ) from exc


@router.get("/approvals")
async def approvals():
    return {
        "approvals": approval_store.list_pending(),
    }


@router.post("/approvals/{approval_id}/decision")
async def decide(
    approval_id: str,
    body: ApprovalDecision,
):
    item = approval_store.decide(
        approval_id,
        body.decision,
        body.note,
    )

    if item is None:
        raise HTTPException(
            status_code=404,
            detail="Pending approval not found",
        )

    return {
        **item,
        "execution": "not_executed",
        "message": (
            "Decision recorded. Use the resume endpoint "
            "to resume an approved task."
            if body.decision == "approve"
            else "Approval rejected. No execution was performed."
        ),
    }


@router.post("/approvals/{approval_id}/resume")
async def resume_approved_task(approval_id: str):
    try:
        return await task_service.resume_approved_task(
            approval_id,
        )

    except LookupError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=409,
            detail=str(exc),
        ) from exc

class TaskSimulationRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)


@router.post("/tasks/simulate")
async def simulate_tasks(body: TaskSimulationRequest):
    """Prepare and persist a task plan without real-world execution."""
    try:
        return await task_service.prepare_and_simulate(body.message)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

# Local development only. Authentication is required before public exposure.
from typing import Any
from app.config import get_settings
from app.core.builtin_tools import register_builtin_tools
from app.core.tool_registry import tool_registry
from app.core.tool_gateway import tool_gateway, ToolValidationError, ToolExecutionError


class ToolInvocation(BaseModel):
    arguments: dict[str, Any] = Field(default_factory=dict)
    approval_id: str | None = None


def _development_tools():
    if get_settings().app_env != "development":
        raise HTTPException(status_code=404, detail="Not found")
    register_builtin_tools(tool_registry)


@router.get("/tools")
async def discover_tools():
    _development_tools()
    return {"tools": [tool_registry.describe(t.name)
                      for t in tool_registry.list_tools()]}


@router.post("/tools/{tool_name}/invoke")
async def invoke_tool(tool_name: str, body: ToolInvocation):
    _development_tools()
    try:
        return await tool_gateway.invoke(tool_name, body.arguments, body.approval_id)
    except ToolValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ToolExecutionError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

class ReasoningRequest(ChatRequest):
    """Explicit reasoning-only workflow; external actions remain simulated separately."""


@router.post("/tasks/reason")
async def reason_tasks(body: ReasoningRequest):
    from app.agents.executor import build_agent_handlers
    from app.core.decomposer import decompose_request
    from app.core.execution_coordinator import ExecutionCoordinator
    from app.core.task_service import _requires_approval

    plan = decompose_request(body.message)
    for task in plan.tasks:
        task.requires_approval = _requires_approval(
            task.description, task.requires_approval
        )
    coordinator = ExecutionCoordinator(
        handlers=build_agent_handlers(body.provider, body.local_only)
    )
    report = await coordinator.run(plan)
    return {
        "mode": "reasoning_only",
        "execution": report.to_dict(),
        "tasks": [
            {"task_id": task.task_id, "agent": task.agent,
             "description": task.description, "status": task.status.value,
             "result": task.result, "error": task.error}
            for task in plan.tasks
        ],
        "message": "Reasoning only; no external actions were performed. "
                   "Blocked tasks cannot be resumed through this endpoint.",
    }
