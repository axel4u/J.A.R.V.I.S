from __future__ import annotations

import copy
import re

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable


ToolHandler = Callable[..., Any]


class ToolCategory(str, Enum):
    SYSTEM = "system"
    FILES = "files"
    DEVELOPER = "developer"
    COMMUNICATION = "communication"
    BROWSER = "browser"


class ToolRisk(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    category: ToolCategory
    risk: ToolRisk
    input_schema: dict[str, Any]
    handler: ToolHandler | None = field(
        default=None,
        repr=False,
        compare=False,
    )

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise TypeError("Tool name must be a string.")

        if not re.fullmatch(
            r"[a-z][a-z0-9_]{1,63}",
            self.name,
        ):
            raise ValueError(
                "Tool name must start with a lowercase letter "
                "and contain only lowercase letters, numbers "
                "and underscores (2-64 characters)."
            )

        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("Tool description cannot be empty.")

        if not isinstance(self.category, ToolCategory):
            raise TypeError("Invalid tool category.")

        if not isinstance(self.risk, ToolRisk):
            raise TypeError("Invalid tool risk level.")

        if not isinstance(self.input_schema, dict):
            raise TypeError("Tool input_schema must be a dictionary.")

        if self.input_schema.get("type") != "object":
            raise ValueError(
                "Tool input schema must have type='object'."
            )

        properties = self.input_schema.get("properties", {})

        if not isinstance(properties, dict):
            raise ValueError(
                "Schema properties must be a dictionary."
            )

        required = self.input_schema.get("required", [])

        if not isinstance(required, list):
            raise ValueError(
                "Schema required must be a list."
            )

        if not all(isinstance(item, str) for item in required):
            raise ValueError(
                "Every required field must be a string."
            )

        unknown_required = set(required) - set(properties)

        if unknown_required:
            raise ValueError(
                "Required fields must exist in properties: "
                f"{sorted(unknown_required)}"
            )

        additional_properties = self.input_schema.get(
            "additionalProperties",
            True,
        )

        if not isinstance(additional_properties, bool):
            raise ValueError(
                "additionalProperties must be a boolean."
            )

        if self.handler is not None and not callable(self.handler):
            raise TypeError("Tool handler must be callable.")

        # Prevent external mutation of the original schema.
        object.__setattr__(
            self,
            "input_schema",
            copy.deepcopy(self.input_schema),
        )

    @property
    def requires_approval(self) -> bool:
        return self.risk in {
            ToolRisk.MEDIUM,
            ToolRisk.HIGH,
        }


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, ToolSpec] = {}

    def register(self, tool: ToolSpec) -> None:
        if not isinstance(tool, ToolSpec):
            raise TypeError(
                "Only ToolSpec instances can be registered."
            )

        if tool.name in self._tools:
            raise ValueError(
                f"Tool '{tool.name}' is already registered."
            )

        self._tools[tool.name] = self._copy_spec(tool)

    def get(self, name: str) -> ToolSpec:
        if name not in self._tools:
            raise KeyError(
                f"Tool '{name}' is not registered."
            )

        return self._copy_spec(self._tools[name])

    def list_tools(
        self,
        category: ToolCategory | None = None,
    ) -> list[ToolSpec]:
        if category is not None and not isinstance(
            category,
            ToolCategory,
        ):
            raise TypeError("Invalid tool category filter.")

        tools = [
            tool
            for tool in self._tools.values()
            if category is None or tool.category == category
        ]

        return [
            self._copy_spec(tool)
            for tool in sorted(
                tools,
                key=lambda item: item.name,
            )
        ]

    def describe(self, name: str) -> dict[str, Any]:
        tool = self.get(name)

        return {
            "name": tool.name,
            "description": tool.description,
            "category": tool.category.value,
            "risk": tool.risk.value,
            "requires_approval": tool.requires_approval,
            "input_schema": copy.deepcopy(tool.input_schema),
            "handler_available": tool.handler is not None,
        }

    def has_tool(self, name: str) -> bool:
        return name in self._tools

    def has_handler(self, name: str) -> bool:
        return self.get(name).handler is not None

    def count(self) -> int:
        return len(self._tools)

    @staticmethod
    def _copy_spec(tool: ToolSpec) -> ToolSpec:
        return ToolSpec(
            name=tool.name,
            description=tool.description,
            category=tool.category,
            risk=tool.risk,
            input_schema=copy.deepcopy(tool.input_schema),
            handler=tool.handler,
        )


# Shared registry instance for the application.
tool_registry = ToolRegistry()