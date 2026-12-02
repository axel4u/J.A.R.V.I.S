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
    conversation_id: str | None = Field(default=None, min_length=1, max_length=128)
    mode: str = Field(default="chat", pattern="^(chat|reason|simulate|auto)$")
    planner: str = Field(default="deterministic", pattern="^(deterministic|model)$")
    provider: str | None = Field(
        default=None,
        pattern="^(auto|openai|ollama|groq|gemini)$",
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
    if body.mode == "auto":
        from app.core.request_router import choose_mode
        from app.core.task_service import _requires_approval
        if not body.message.strip():
            raise HTTPException(status_code=422, detail="Message cannot be empty")
        decision = choose_mode(body.message)
        if _requires_approval(body.message, False):
            # Simulation cannot dispatch external actions.
            return await simulate_tasks(TaskSimulationRequest(message=body.message))
        if decision["mode"] == "clarify":
            language = body.response_language if body.response_language != "auto" else decision["language"]
            questions = {
                "bengali": "আপনি কোন কাজটি আগে করতে চান? একটু বিস্তারিত বলবেন?",
                "hindi": "आप कौन सा काम पहले करना चाहते हैं? कृपया थोड़ा स्पष्ट करें।",
            }
            return {"mode": "clarification", "execution_status": "not_executed",
                    "reply": questions.get(language, "Which task should I prioritize? Please clarify your intended outcome."),
                    "conversation_id": body.conversation_id}
        body = body.model_copy(update={"mode": decision["mode"]})
    if body.mode == "reason":
        return await reason_tasks(ReasoningRequest(**body.model_dump()))
    if body.mode == "simulate":
        return await simulate_tasks(TaskSimulationRequest(message=body.message))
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
    if get_settings().app_env != "development":
        raise HTTPException(status_code=404, detail="Not found")
    if not body.message.strip():
        raise HTTPException(status_code=422, detail="Message cannot be empty")
    from app.agents.executor import build_agent_handlers
    from app.core.decomposer import decompose_request
    from app.core.execution_coordinator import ExecutionCoordinator
    from app.core.task_service import _requires_approval

    if body.planner == "model":
        from app.core.cognitive_planner import propose_plan
        try:
            plan = await propose_plan(body.message, body.provider, body.local_only)
        except (ValueError, RuntimeError, TimeoutError) as exc:
            raise HTTPException(status_code=503, detail="Model planning failed; no tasks executed") from exc
    else:
        plan = decompose_request(body.message)
    for task in plan.tasks:
        task.requires_approval = _requires_approval(
            task.description, task.requires_approval
        )
    from app.core.database import db
    from app.core.events import event_hub
    from app.core.task_service import _determine_plan_status

    from app.core.conversation_memory import conversation_id, load_context, record_turn
    from app.core.synthesis import synthesize
    try:
        session = conversation_id(body.conversation_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid conversation ID") from exc
    context = load_context(session)
    db.save_task_plan(plan.plan_id, plan.user_request, status="running")
    for task in plan.tasks:
        db.save_task({"plan_id": plan.plan_id, "task_id": task.task_id,
                      "description": task.description, "agent": task.agent,
                      "dependencies": task.dependencies, "priority": task.priority,
                      "requires_approval": task.requires_approval})

    async def on_state(task):
        db.update_task(task.task_id, task.status.value, task.result,
                       task.error, plan_id=plan.plan_id)
        await event_hub.publish({"type": "task.state", "plan_id": plan.plan_id,
                                 "task_id": task.task_id, "agent": task.agent,
                                 "status": task.status.value})

    coordinator = ExecutionCoordinator(
        handlers=build_agent_handlers(body.provider, body.local_only,
                                      body.response_language, body.message, context=context),
        on_task_state=on_state,
    )
    try:
        report = await coordinator.run(plan)
    except BaseException:
        db.update_plan_status(plan.plan_id, "failed")
        raise
    status = _determine_plan_status(report)
    db.update_plan_status(plan.plan_id, status)
    await event_hub.publish({"type": "plan.state", "plan_id": plan.plan_id,
                             "status": status})
    reply = synthesize(plan)
    record_turn(session, body.message, reply, provider="reasoning_only")
    return {
        "conversation_id": session,
        "reply": reply,
        "mode": "reasoning_only",
        "planner": body.planner,
        "plan_id": plan.plan_id,
        "status": status,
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


@router.get("/tasks/{plan_id}")
async def get_plan(plan_id: str):
    from app.core.database import db
    if get_settings().app_env != "development":
        raise HTTPException(status_code=404, detail="Not found")
    plan = db.get_task_plan(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    return plan


@router.post("/tasks/tools")
async def bounded_tools(body: ChatRequest):
    """Explicit opt-in; only deterministic low-risk tools are available."""
    from app.core.agent_loop import run_agent_loop
    from app.core.task_service import _requires_approval
    if _requires_approval(body.message, False):
        raise HTTPException(status_code=422, detail="Consequential requests are not supported in this loop")
    try:
        from app.core.conversation_memory import conversation_id, load_context, record_turn
        session = conversation_id(body.conversation_id)
        result = await run_agent_loop(body.message, body.provider, body.local_only,
                                      context=load_context(session))
        record_turn(session, body.message, result["reply"], provider="bounded_tools")
        return {**result, "conversation_id": session}
    except (ValueError, RuntimeError, TimeoutError) as exc:
        raise HTTPException(status_code=422, detail="Bounded tool workflow could not complete") from exc


@router.get("/conversations/{session_id}/history")
async def conversation_history(session_id: str):
    from app.core.conversation_memory import conversation_id, load_context
    try:
        return {"conversation_id": session_id, "messages": load_context(conversation_id(session_id))}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/conversations/{session_id}/history")
async def delete_conversation_history(session_id: str):
    from app.core.conversation_memory import conversation_id, clear_history
    try:
        count = clear_history(conversation_id(session_id))
        return {"conversation_id": session_id, "deleted_messages": count,
                "scope": "message history only; task and audit records retained"}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/workspace/files")
async def workspace_files(path: str = "."):
    from app.core.workspace import list_workspace
    try:
        return {"entries": list_workspace(path)}
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail="Workspace path unavailable") from exc


@router.get("/workspace/read")
async def workspace_read(path: str):
    from app.core.workspace import read_workspace_file
    try:
        return {"path": path, "content": read_workspace_file(path)}
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail="Workspace file unavailable") from exc


class CodeReviewRequest(BaseModel):
    cloud_consent: bool = False
    source_sha256: str = Field(default='', max_length=64)
    path: str = Field(min_length=1, max_length=1024)
    question: str = Field(default="Review this file for bugs and improvements", min_length=1, max_length=2000)


@router.post("/workspace/review")
async def workspace_review(body: CodeReviewRequest):
    from app.core.code_review import review_file
    try:
        return await review_file(body.path, body.question, body.cloud_consent, body.source_sha256) if body.cloud_consent else await review_file(body.path, body.question)
    except (ValueError, OSError) as exc:
        raise HTTPException(status_code=422, detail="Workspace review input unavailable") from exc
    except (RuntimeError, TimeoutError) as exc:
        raise HTTPException(status_code=503, detail="Review model unavailable") from exc


@router.get("/integrations/github/{owner}/{repo}")
async def github_repository(owner: str, repo: str):
    from app.integrations.github import repository_metadata
    try:
        return await repository_metadata(owner, repo)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid repository identifier") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="GitHub repository unavailable") from exc


@router.get("/integrations/github/{owner}/{repo}/source")
async def github_source(owner: str, repo: str, path: str, commit: str):
    from app.integrations.github_source import fetch_source
    try:
        return await fetch_source(owner, repo, path, commit)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="Invalid source request") from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail="GitHub source unavailable") from exc


from app.core.evidence_review import Evidence


class EvidenceRequest(BaseModel):
    cloud_consent: bool = False
    question: str = Field(min_length=1, max_length=2000)
    evidence: list[Evidence] = Field(min_length=1, max_length=5)


@router.post("/research/evidence")
async def research_evidence(body: EvidenceRequest):
    from app.core.evidence_review import review_evidence
    try:
        return await review_evidence(body.question, body.evidence, "groq" if body.cloud_consent else "ollama", not body.cloud_consent)
    except (ValueError, RuntimeError, TimeoutError) as exc:
        raise HTTPException(status_code=422, detail="Evidence review could not complete") from exc


@router.post("/chat/stream")
async def stream_chat(body: ChatRequest):
    import asyncio
    import json
    from fastapi.responses import StreamingResponse
    if body.mode != "chat" or body.provider != "groq" or body.local_only or get_settings().local_only:
        raise HTTPException(422, "Streaming requires explicit Groq cloud chat")
    async def events():
        queue = asyncio.Queue(maxsize=16)
        async def delta(text):
            await queue.put({"type": "delta", "text": text})
        async def run():
            try:
                result = await orchestrator.handle(message=body.message, conversation_id=body.conversation_id,
                    requested_provider="groq", local_only=False, response_language=body.response_language, on_delta=delta)
                await queue.put({"type": "done", "result": result})
            except Exception:
                await queue.put({"type": "error", "message": "Cloud response interrupted"})
        task = asyncio.create_task(run())
        try:
            while True:
                event = await queue.get()
                yield json.dumps(event, ensure_ascii=False) + "\n"
                if event["type"] != "delta":
                    break
        finally:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
    return StreamingResponse(events(), media_type="application/x-ndjson", headers={"Cache-Control": "no-store"})


class ProviderProbe(BaseModel):
    provider: str = Field(pattern="^(groq|gemini)$")
    cloud_consent: bool = False

@router.post("/providers/probe")
async def probe_provider(body: ProviderProbe):
    import time
    from app.providers.router import select_provider
    if not body.cloud_consent or get_settings().local_only:
        raise HTTPException(403, "Cloud probe requires consent")
    started = time.monotonic()
    try:
        provider = select_provider(body.provider, False)
        reply = await provider.generate("Reply with OK only.", [{"role": "user", "content": "Connectivity test"}])
        return {"provider": body.provider, "inference": bool(reply.strip()), "elapsed_ms": round((time.monotonic()-started)*1000)}
    except RuntimeError:
        return {"provider": body.provider, "inference": False, "elapsed_ms": round((time.monotonic()-started)*1000)}


@router.get("/internet/status")
async def internet_status():
    import os
    return {"enabled": os.getenv("JARVIS_INTERNET_ENABLED") == "1" and not get_settings().local_only,
            "weather": True, "sports": bool(os.getenv("FOOTBALL_DATA_API_KEY")), "search": bool(os.getenv("TAVILY_API_KEY"))}
