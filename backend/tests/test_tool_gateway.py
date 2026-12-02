
import asyncio

import pytest

from app.core.approvals import approval_store
from app.core.database import db
from app.core.permission_engine import PermissionStatus
from app.core.tool_gateway import (
    ToolGateway,
    ToolValidationError,
)
from app.core.tool_registry import (
    ToolCategory,
    ToolRegistry,
    ToolRisk,
    ToolSpec,
)


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):
    monkeypatch.setattr(
        db,
        "path",
        str(tmp_path / "gateway_test.sqlite3"),
    )
    db.initialize()
    return db


def make_tool(
    registry,
    risk=ToolRisk.LOW,
    handler=None,
    name="test_tool",
):
    tool = ToolSpec(
        name=name,
        description="Gateway test tool",
        category=ToolCategory.SYSTEM,
        risk=risk,
        input_schema={
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "minLength": 1,
                }
            },
            "required": ["message"],
            "additionalProperties": False,
        },
        handler=handler,
    )
    registry.register(tool)
    return tool


@pytest.mark.asyncio
async def test_low_risk_tool_executes_without_approval(
    isolated_database,
):
    calls = []

    def handler(message):
        calls.append(message)
        return {"received": message}

    registry = ToolRegistry()
    make_tool(registry, handler=handler)

    gateway = ToolGateway(registry)

    result = await gateway.invoke(
        "test_tool",
        {"message": "hello"},
    )

    assert result["status"] == "completed"
    assert result["result"] == {"received": "hello"}
    assert calls == ["hello"]


@pytest.mark.asyncio
async def test_medium_risk_tool_creates_approval_without_execution(
    isolated_database,
):
    calls = []

    def handler(message):
        calls.append(message)
        return {"sent": True}

    registry = ToolRegistry()
    make_tool(
        registry,
        risk=ToolRisk.MEDIUM,
        handler=handler,
    )

    gateway = ToolGateway(registry)

    result = await gateway.invoke(
        "test_tool",
        {"message": "send this"},
    )

    assert result["status"] == "awaiting_approval"
    assert result["approval_id"]
    assert calls == []

    approval = approval_store.get(result["approval_id"])

    assert approval["status"] == "pending"
    assert approval["tool_name"] == "test_tool"
    assert approval["action"] == "execute_tool"


@pytest.mark.asyncio
async def test_approved_tool_executes_successfully_once(
    isolated_database,
):
    calls = []

    def handler(message):
        calls.append(message)
        return {"sent": True}

    registry = ToolRegistry()
    make_tool(
        registry,
        risk=ToolRisk.HIGH,
        handler=handler,
    )

    gateway = ToolGateway(registry)

    pending = await gateway.invoke(
        "test_tool",
        {"message": "approved action"},
    )

    approval_store.decide(
        pending["approval_id"],
        "approve",
        "User approved",
    )

    result = await gateway.invoke(
        "test_tool",
        {"message": "approved action"},
        approval_id=pending["approval_id"],
    )

    assert result["status"] == "completed"
    assert calls == ["approved action"]

    approval = approval_store.get(pending["approval_id"])
    assert approval["consumed_at"] is not None


@pytest.mark.asyncio
async def test_consumed_approval_cannot_be_reused(
    isolated_database,
):
    calls = []

    def handler(message):
        calls.append(message)
        return {"done": True}

    registry = ToolRegistry()
    make_tool(
        registry,
        risk=ToolRisk.HIGH,
        handler=handler,
    )

    gateway = ToolGateway(registry)

    pending = await gateway.invoke(
        "test_tool",
        {"message": "one time"},
    )

    approval_store.decide(
        pending["approval_id"],
        "approve",
        None,
    )

    await gateway.invoke(
        "test_tool",
        {"message": "one time"},
        approval_id=pending["approval_id"],
    )

    with pytest.raises(PermissionError):
        await gateway.invoke(
            "test_tool",
            {"message": "one time"},
            approval_id=pending["approval_id"],
        )

    assert calls == ["one time"]


@pytest.mark.asyncio
async def test_approval_cannot_be_used_with_modified_arguments(
    isolated_database,
):
    calls = []

    def handler(message):
        calls.append(message)
        return {"done": True}

    registry = ToolRegistry()
    make_tool(
        registry,
        risk=ToolRisk.HIGH,
        handler=handler,
    )

    gateway = ToolGateway(registry)

    pending = await gateway.invoke(
        "test_tool",
        {"message": "original"},
    )

    approval_store.decide(
        pending["approval_id"],
        "approve",
        None,
    )

    with pytest.raises(PermissionError, match="arguments"):
        await gateway.invoke(
            "test_tool",
            {"message": "modified"},
            approval_id=pending["approval_id"],
        )

    assert calls == []


@pytest.mark.asyncio
async def test_approval_cannot_be_used_for_another_tool(
    isolated_database,
):
    calls = []

    registry = ToolRegistry()

    make_tool(
        registry,
        risk=ToolRisk.HIGH,
        handler=lambda message: calls.append(message),
        name="first_tool",
    )

    make_tool(
        registry,
        risk=ToolRisk.HIGH,
        handler=lambda message: calls.append(message),
        name="second_tool",
    )

    gateway = ToolGateway(registry)

    pending = await gateway.invoke(
        "first_tool",
        {"message": "original"},
    )

    approval_store.decide(
        pending["approval_id"],
        "approve",
        None,
    )

    with pytest.raises(PermissionError, match="tool"):
        await gateway.invoke(
            "second_tool",
            {"message": "original"},
            approval_id=pending["approval_id"],
        )

    assert calls == []


@pytest.mark.asyncio
async def test_invalid_arguments_are_rejected(
    isolated_database,
):
    calls = []

    registry = ToolRegistry()
    make_tool(
        registry,
        handler=lambda message: calls.append(message),
    )

    gateway = ToolGateway(registry)

    with pytest.raises(ToolValidationError):
        await gateway.invoke(
            "test_tool",
            {"message": 123},
        )

    with pytest.raises(ToolValidationError):
        await gateway.invoke(
            "test_tool",
            {"unexpected": "value"},
        )

    assert calls == []


@pytest.mark.asyncio
async def test_handler_failure_is_recorded_in_audit(
    isolated_database,
):
    def handler(message):
        raise RuntimeError("Simulated handler failure")

    registry = ToolRegistry()
    make_tool(registry, handler=handler)

    gateway = ToolGateway(registry)

    result = await gateway.invoke(
        "test_tool",
        {"message": "trigger failure"},
    )

    assert result["status"] == "failed"

    audit = db.get_tool_audit(result["execution_id"])

    assert audit is not None
    assert audit["execution_status"] == "failed"
    assert "Simulated handler failure" in audit["error"]


@pytest.mark.asyncio
async def test_async_handler_executes_successfully(
    isolated_database,
):
    async def handler(message):
        await asyncio.sleep(0)
        return {"async_result": message}

    registry = ToolRegistry()
    make_tool(registry, handler=handler)

    gateway = ToolGateway(registry)

    result = await gateway.invoke(
        "test_tool",
        {"message": "async"},
    )

    assert result["status"] == "completed"
    assert result["result"] == {"async_result": "async"}


@pytest.mark.asyncio
async def test_two_requests_cannot_consume_same_approval(
    isolated_database,
):
    calls = []

    async def handler(message):
        await asyncio.sleep(0.05)
        calls.append(message)
        return {"done": True}

    registry = ToolRegistry()
    make_tool(
        registry,
        risk=ToolRisk.HIGH,
        handler=handler,
    )

    gateway = ToolGateway(registry)

    pending = await gateway.invoke(
        "test_tool",
        {"message": "concurrent"},
    )

    approval_store.decide(
        pending["approval_id"],
        "approve",
        None,
    )

    results = await asyncio.gather(
        gateway.invoke(
            "test_tool",
            {"message": "concurrent"},
            approval_id=pending["approval_id"],
        ),
        gateway.invoke(
            "test_tool",
            {"message": "concurrent"},
            approval_id=pending["approval_id"],
        ),
        return_exceptions=True,
    )

    completed = [
        item for item in results
        if isinstance(item, dict)
        and item["status"] == "completed"
    ]

    rejected = [
        item for item in results
        if isinstance(item, PermissionError)
    ]

    assert len(completed) == 1
    assert len(rejected) == 1
    assert calls == ["concurrent"]
