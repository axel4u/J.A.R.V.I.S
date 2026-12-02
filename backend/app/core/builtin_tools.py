"""Small, deterministic tools with no external side effects."""
from datetime import datetime, timezone

from app.core.tool_registry import ToolCategory, ToolRegistry, ToolRisk, ToolSpec


def utc_time():
    return {"utc": datetime.now(timezone.utc).isoformat()}


def text_statistics(text: str):
    return {"characters": len(text), "words": len(text.split()),
            "lines": len(text.splitlines())}


def register_builtin_tools(registry: ToolRegistry):
    specs = [
        ToolSpec("utc_time", "Return the current UTC time.",
                 ToolCategory.SYSTEM, ToolRisk.LOW,
                 {"type": "object", "properties": {}, "additionalProperties": False},
                 utc_time),
        ToolSpec("text_statistics", "Count characters, words and lines.",
                 ToolCategory.SYSTEM, ToolRisk.LOW,
                 {"type": "object", "properties": {
                     "text": {"type": "string", "maxLength": 8000}},
                  "required": ["text"], "additionalProperties": False},
                 text_statistics),
    ]
    for spec in specs:
        if not registry.has_tool(spec.name):
            registry.register(spec)
