import pytest

from app.core.permission_engine import (
    ApprovalStatus,
    PermissionEngine,
    PermissionStatus,
)
from app.core.tool_registry import (
    ToolCategory,
    ToolRisk,
    ToolSpec,
)


def make_tool(risk=ToolRisk.LOW):
    return ToolSpec(
        name="test_tool",
        description="Permission engine test tool",
        category=ToolCategory.SYSTEM,
        risk=risk,
        input_schema={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
    )


def test_low_risk_tool_is_allowed_by_default():
    engine = PermissionEngine()

    result = engine.evaluate(make_tool(ToolRisk.LOW))

    assert result.status == PermissionStatus.ALLOWED
    assert result.allowed is True


def test_medium_risk_tool_requires_approval():
    engine = PermissionEngine()

    result = engine.evaluate(make_tool(ToolRisk.MEDIUM))

    assert result.status == PermissionStatus.REQUIRES_APPROVAL
    assert result.requires_approval is True


def test_high_risk_tool_requires_approval():
    engine = PermissionEngine()

    result = engine.evaluate(make_tool(ToolRisk.HIGH))

    assert result.status == PermissionStatus.REQUIRES_APPROVAL


def test_approved_medium_risk_tool_is_allowed():
    engine = PermissionEngine()

    result = engine.evaluate(
        make_tool(ToolRisk.MEDIUM),
        ApprovalStatus.APPROVED,
    )

    assert result.status == PermissionStatus.ALLOWED


def test_approved_high_risk_tool_is_allowed():
    engine = PermissionEngine()

    result = engine.evaluate(
        make_tool(ToolRisk.HIGH),
        ApprovalStatus.APPROVED,
    )

    assert result.status == PermissionStatus.ALLOWED


def test_pending_approval_does_not_allow_medium_risk_tool():
    engine = PermissionEngine()

    result = engine.evaluate(
        make_tool(ToolRisk.MEDIUM),
        ApprovalStatus.PENDING,
    )

    assert result.status == PermissionStatus.REQUIRES_APPROVAL
    assert result.allowed is False


def test_pending_approval_does_not_allow_high_risk_tool():
    engine = PermissionEngine()

    result = engine.evaluate(
        make_tool(ToolRisk.HIGH),
        ApprovalStatus.PENDING,
    )

    assert result.status == PermissionStatus.REQUIRES_APPROVAL


def test_rejected_approval_denies_low_risk_tool():
    engine = PermissionEngine()

    result = engine.evaluate(
        make_tool(ToolRisk.LOW),
        ApprovalStatus.REJECTED,
    )

    assert result.status == PermissionStatus.DENIED


def test_rejected_approval_denies_high_risk_tool():
    engine = PermissionEngine()

    result = engine.evaluate(
        make_tool(ToolRisk.HIGH),
        ApprovalStatus.REJECTED,
    )

    assert result.status == PermissionStatus.DENIED
    assert result.allowed is False


def test_invalid_tool_type_is_rejected():
    engine = PermissionEngine()

    with pytest.raises(TypeError):
        engine.evaluate("send_email")


def test_invalid_approval_status_is_rejected():
    engine = PermissionEngine()

    with pytest.raises(TypeError):
        engine.evaluate(
            make_tool(ToolRisk.HIGH),
            "approved",
        )


def test_decision_contains_a_serializable_summary():
    engine = PermissionEngine()

    result = engine.evaluate(make_tool(ToolRisk.HIGH))

    data = result.to_dict()

    assert data["tool_name"] == "test_tool"
    assert data["risk"] == "high"
    assert data["status"] == "requires_approval"
    assert data["allowed"] is False
    assert data["requires_approval"] is True