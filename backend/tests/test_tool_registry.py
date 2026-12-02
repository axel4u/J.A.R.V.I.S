import pytest

from app.core.tool_registry import (
    ToolCategory,
    ToolRegistry,
    ToolRisk,
    ToolSpec,
)


def make_tool(
    name="get_system_info",
    category=ToolCategory.SYSTEM,
    risk=ToolRisk.LOW,
    handler=None,
):
    return ToolSpec(
        name=name,
        description="Get basic system information",
        category=category,
        risk=risk,
        input_schema={
            "type": "object",
            "properties": {},
            "required": [],
            "additionalProperties": False,
        },
        handler=handler,
    )


def test_register_and_retrieve_tool():
    registry = ToolRegistry()
    tool = make_tool()

    registry.register(tool)

    retrieved = registry.get("get_system_info")

    assert retrieved.name == "get_system_info"
    assert retrieved.category == ToolCategory.SYSTEM


def test_duplicate_tool_registration_is_rejected():
    registry = ToolRegistry()

    registry.register(make_tool())

    with pytest.raises(ValueError, match="already registered"):
        registry.register(make_tool())


def test_unknown_tool_raises_key_error():
    registry = ToolRegistry()

    with pytest.raises(KeyError):
        registry.get("unknown_tool")


def test_low_risk_tool_does_not_require_approval():
    tool = make_tool(risk=ToolRisk.LOW)

    assert tool.requires_approval is False


def test_medium_risk_tool_requires_approval():
    tool = make_tool(risk=ToolRisk.MEDIUM)

    assert tool.requires_approval is True


def test_high_risk_tool_requires_approval():
    tool = make_tool(risk=ToolRisk.HIGH)

    assert tool.requires_approval is True


def test_category_filter_returns_matching_tools():
    registry = ToolRegistry()

    registry.register(make_tool())

    registry.register(
        make_tool(
            name="inspect_repository",
            category=ToolCategory.DEVELOPER,
        )
    )

    tools = registry.list_tools(
        category=ToolCategory.DEVELOPER
    )

    assert len(tools) == 1
    assert tools[0].name == "inspect_repository"


def test_tool_metadata_does_not_expose_handler():
    registry = ToolRegistry()

    registry.register(make_tool())

    metadata = registry.describe("get_system_info")

    assert metadata["handler_available"] is False
    assert "handler" not in metadata


def test_invalid_tool_name_is_rejected():
    with pytest.raises(ValueError):
        make_tool(name="Delete Files!")


def test_invalid_input_schema_is_rejected():
    with pytest.raises(ValueError):
        ToolSpec(
            name="invalid_schema",
            description="Invalid schema test",
            category=ToolCategory.SYSTEM,
            risk=ToolRisk.LOW,
            input_schema={"type": "string"},
        )


def test_required_fields_must_exist_in_properties():
    with pytest.raises(ValueError):
        ToolSpec(
            name="invalid_required",
            description="Invalid required field test",
            category=ToolCategory.SYSTEM,
            risk=ToolRisk.LOW,
            input_schema={
                "type": "object",
                "properties": {},
                "required": ["missing_field"],
            },
        )


def test_registry_does_not_mutate_original_schema():
    registry = ToolRegistry()

    schema = {
        "type": "object",
        "properties": {},
    }

    tool = ToolSpec(
        name="schema_test",
        description="Schema isolation test",
        category=ToolCategory.SYSTEM,
        risk=ToolRisk.LOW,
        input_schema=schema,
    )

    registry.register(tool)

    schema["properties"]["unexpected"] = {
        "type": "string"
    }

    retrieved = registry.get("schema_test")

    assert "unexpected" not in retrieved.input_schema["properties"]


def test_handler_is_registered_without_being_executed():
    calls = []

    def handler():
        calls.append("executed")

    registry = ToolRegistry()
    registry.register(make_tool(handler=handler))

    assert registry.has_handler("get_system_info")
    assert calls == []


def test_tools_are_returned_in_deterministic_order():
    registry = ToolRegistry()

    registry.register(make_tool(name="z_tool"))
    registry.register(make_tool(name="a_tool"))

    names = [
        tool.name
        for tool in registry.list_tools()
    ]

    assert names == ["a_tool", "z_tool"]
