
from __future__ import annotations

import asyncio
import hashlib
import inspect
import json
from datetime import datetime, timezone
from uuid import uuid4
from typing import Any

from app.core.approvals import approval_store
from app.core.database import db
from app.core.permission_engine import (
    ApprovalStatus,
    PermissionStatus,
    permission_engine,
)
from app.core.tool_registry import (
    ToolRegistry,
    ToolRisk,
    ToolSpec,
    tool_registry,
)


class ToolValidationError(ValueError):
    pass


class ToolExecutionError(RuntimeError):
    pass


def _canonical_json(value: Any) -> str:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ToolValidationError(
            "Tool arguments must contain valid JSON values."
        ) from exc


def _matches_type(value: Any, expected: str) -> bool:
    if expected == "object":
        return isinstance(value, dict)
    if expected == "array":
        return isinstance(value, list)
    if expected == "string":
        return isinstance(value, str)
    if expected == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected == "number":
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
        )
    if expected == "boolean":
        return isinstance(value, bool)
    if expected == "null":
        return value is None
    return False


def _validate_value(value: Any, schema: dict, path: str) -> None:
    supported_keywords = {
        "type",
        "properties",
        "required",
        "additionalProperties",
        "enum",
        "minimum",
        "maximum",
        "minLength",
        "maxLength",
        "items",
        "minItems",
        "maxItems",
    }

    unsupported = set(schema) - supported_keywords
    if unsupported:
        raise ToolValidationError(
            f"Unsupported schema keywords at {path}: "
            f"{', '.join(sorted(unsupported))}"
        )

    expected_type = schema.get("type")

    if expected_type is not None:
        if not _matches_type(value, expected_type):
            raise ToolValidationError(
                f"{path} must be of type '{expected_type}'."
            )

    if "enum" in schema and value not in schema["enum"]:
        raise ToolValidationError(
            f"{path} must be one of the allowed values."
        )

    if isinstance(value, dict):
        properties = schema.get("properties", {})
        required = schema.get("required", [])

        missing = [
            key for key in required
            if key not in value
        ]
        if missing:
            raise ToolValidationError(
                f"{path} is missing required fields: "
                f"{', '.join(missing)}"
            )

        if schema.get("additionalProperties", True) is False:
            unexpected = set(value) - set(properties)
            if unexpected:
                raise ToolValidationError(
                    f"{path} contains unexpected fields: "
                    f"{', '.join(sorted(unexpected))}"
                )

        for key, item in value.items():
            if key in properties:
                _validate_value(
                    item,
                    properties[key],
                    f"{path}.{key}",
                )

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ToolValidationError(
                f"{path} must contain at least "
                f"{schema['minItems']} items."
            )

        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ToolValidationError(
                f"{path} must contain at most "
                f"{schema['maxItems']} items."
            )

        item_schema = schema.get("items")
        if item_schema is not None:
            for index, item in enumerate(value):
                _validate_value(
                    item,
                    item_schema,
                    f"{path}[{index}]",
                )

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ToolValidationError(
                f"{path} is shorter than the minimum length."
            )

        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ToolValidationError(
                f"{path} exceeds the maximum length."
            )

    if (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    ):
        if "minimum" in schema and value < schema["minimum"]:
            raise ToolValidationError(
                f"{path} is below the minimum value."
            )

        if "maximum" in schema and value > schema["maximum"]:
            raise ToolValidationError(
                f"{path} exceeds the maximum value."
            )


class ToolGateway:
    def __init__(
        self,
        registry: ToolRegistry | None = None,
    ):
        self.registry = registry or tool_registry

    @staticmethod
    def _validate_arguments(
        tool: ToolSpec,
        arguments: dict[str, Any],
    ) -> str:
        if not isinstance(arguments, dict):
            raise ToolValidationError(
                "Tool arguments must be a dictionary."
            )

        _validate_value(
            arguments,
            tool.input_schema,
            "arguments",
        )

        return _canonical_json(arguments)

    @staticmethod
    def _audit(
        execution_id: str,
        tool: ToolSpec,
        arguments_json: str,
        permission_status: str,
        execution_status: str,
        approval_id: str | None = None,
    ) -> None:
        db.save_tool_audit(
            execution_id=execution_id,
            tool_name=tool.name,
            arguments_json=arguments_json,
            risk=tool.risk.value,
            permission_status=permission_status,
            execution_status=execution_status,
            approval_id=approval_id,
        )

    async def _dispatch(
        self,
        handler,
        arguments: dict[str, Any],
    ) -> Any:
        if inspect.iscoroutinefunction(handler):
            return await handler(**arguments)

        result = await asyncio.to_thread(
            handler,
            **arguments,
        )

        if inspect.isawaitable(result):
            return await result

        return result

    async def invoke(
        self,
        tool_name: str,
        arguments: dict[str, Any],
        approval_id: str | None = None,
    ) -> dict[str, Any]:
        execution_id = str(uuid4())

        # 1. Registry lookup.
        try:
            tool = self.registry.get(tool_name)
        except KeyError:
            raise ToolValidationError(
                f"Tool '{tool_name}' is not registered."
            )

        if tool.handler is None:
            raise ToolExecutionError(
                f"Tool '{tool_name}' has no registered handler."
            )

        # 2. Validate and canonicalize arguments.
        arguments_json = self._validate_arguments(
            tool,
            arguments,
        )
        arguments_hash = hashlib.sha256(
            arguments_json.encode("utf-8")
        ).hexdigest()

        # 3. Verify persisted approval, if supplied.
        approval_status = None
        approval = None

        if approval_id is not None:
            approval = approval_store.get(approval_id)

            if approval is None:
                raise PermissionError(
                    "The supplied approval does not exist."
                )

            if approval.get("action") != "execute_tool":
                raise PermissionError(
                    "This approval is not for tool execution."
                )

            if approval.get("tool_name") != tool.name:
                raise PermissionError(
                    "Approval does not match the requested tool."
                )

            if approval.get("arguments_hash") != arguments_hash:
                raise PermissionError(
                    "Approval does not match the requested arguments."
                )

            if approval.get("status") == "rejected":
                approval_status = ApprovalStatus.REJECTED
            elif approval.get("status") == "approved":
                approval_status = ApprovalStatus.APPROVED
            else:
                approval_status = ApprovalStatus.PENDING

        # 4. Evaluate permission.
        decision = permission_engine.evaluate(
            tool,
            approval_status,
        )

        if decision.status == PermissionStatus.DENIED:
            self._audit(
                execution_id,
                tool,
                arguments_json,
                decision.status.value,
                "denied",
                approval_id,
            )
            return {
                "execution_id": execution_id,
                "status": "denied",
                "tool_name": tool.name,
                "reason": decision.reason,
            }

        # 5. Create approval request instead of executing.
        if decision.status == PermissionStatus.REQUIRES_APPROVAL:
            if approval_id is not None:
                return {
                    "execution_id": execution_id,
                    "status": "awaiting_approval",
                    "tool_name": tool.name,
                    "approval_id": approval_id,
                    "reason": decision.reason,
                }

            approval = approval_store.create_tool_approval(
                tool_name=tool.name,
                arguments_hash=arguments_hash,
                arguments_json=arguments_json,
                description=(
                    f"Execute tool '{tool.name}' "
                    f"with the requested arguments."
                ),
            )

            self._audit(
                execution_id,
                tool,
                arguments_json,
                decision.status.value,
                "awaiting_approval",
                approval["id"],
            )

            return {
                "execution_id": execution_id,
                "status": "awaiting_approval",
                "tool_name": tool.name,
                "approval_id": approval["id"],
                "reason": decision.reason,
            }

        # 6. Atomically consume approved tool request.
        if tool.risk != ToolRisk.LOW:
            if approval_id is None:
                raise PermissionError(
                    "Explicit approval is required."
                )

            consumed = approval_store.consume_tool_approval(
                approval_id=approval_id,
                tool_name=tool.name,
                arguments_hash=arguments_hash,
            )

            if not consumed:
                raise PermissionError(
                    "Approval is invalid, expired, or already consumed."
                )

        # 7. Create audit record before dispatch.
        self._audit(
            execution_id,
            tool,
            arguments_json,
            decision.status.value,
            "running",
            approval_id,
        )

        # 8. Execute registered handler.
        try:
            result = await self._dispatch(
                tool.handler,
                arguments,
            )

            result_json = _canonical_json(result)

            db.complete_tool_audit(
                execution_id=execution_id,
                execution_status="completed",
                result_json=result_json,
            )

            return {
                "execution_id": execution_id,
                "status": "completed",
                "tool_name": tool.name,
                "result": result,
            }

        except Exception as exc:
            db.complete_tool_audit(
                execution_id=execution_id,
                execution_status="failed",
                error=f"{type(exc).__name__}: {exc}",
            )

            return {
                "execution_id": execution_id,
                "status": "failed",
                "tool_name": tool.name,
                "error": f"{type(exc).__name__}: {exc}",
            }


tool_gateway = ToolGateway()
