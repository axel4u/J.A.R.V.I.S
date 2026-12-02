from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from app.core.tool_registry import ToolRisk, ToolSpec


class PermissionStatus(str, Enum):
    ALLOWED = "allowed"
    REQUIRES_APPROVAL = "requires_approval"
    DENIED = "denied"


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True)
class PermissionDecision:
    tool_name: str
    risk: ToolRisk
    status: PermissionStatus
    reason: str

    @property
    def allowed(self) -> bool:
        return self.status == PermissionStatus.ALLOWED

    @property
    def requires_approval(self) -> bool:
        return self.status == PermissionStatus.REQUIRES_APPROVAL

    def to_dict(self) -> dict[str, str | bool]:
        return {
            "tool_name": self.tool_name,
            "risk": self.risk.value,
            "status": self.status.value,
            "reason": self.reason,
            "allowed": self.allowed,
            "requires_approval": self.requires_approval,
        }


class PermissionEngine:
    """
    Evaluates tool risk and approval requirements.

    This class does not execute tools or retrieve approvals.
    Approval status must come from a trusted server-side
    verification process, never directly from an AI model
    or an untrusted client request.
    """

    def evaluate(
        self,
        tool: ToolSpec,
        approval_status: ApprovalStatus | None = None,
    ) -> PermissionDecision:

        if not isinstance(tool, ToolSpec):
            raise TypeError(
                "Permission evaluation requires a ToolSpec."
            )

        if (
            approval_status is not None
            and not isinstance(approval_status, ApprovalStatus)
        ):
            raise TypeError(
                "Approval status must be an ApprovalStatus value."
            )

        if approval_status == ApprovalStatus.REJECTED:
            return PermissionDecision(
                tool_name=tool.name,
                risk=tool.risk,
                status=PermissionStatus.DENIED,
                reason="The requested action was rejected.",
            )

        if tool.risk == ToolRisk.LOW:
            return PermissionDecision(
                tool_name=tool.name,
                risk=tool.risk,
                status=PermissionStatus.ALLOWED,
                reason="Low-risk tool permitted by default policy.",
            )

        if approval_status == ApprovalStatus.APPROVED:
            return PermissionDecision(
                tool_name=tool.name,
                risk=tool.risk,
                status=PermissionStatus.ALLOWED,
                reason="Required approval has been verified.",
            )

        if approval_status == ApprovalStatus.PENDING:
            reason = "The required human approval is still pending."
        else:
            reason = "This tool requires explicit human approval."

        return PermissionDecision(
            tool_name=tool.name,
            risk=tool.risk,
            status=PermissionStatus.REQUIRES_APPROVAL,
            reason=reason,
        )


permission_engine = PermissionEngine()