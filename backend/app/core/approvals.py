
from __future__ import annotations

import json
from datetime import datetime, timezone
from uuid import uuid4

from app.core.database import db


class ApprovalStore:
    def create(
        self,
        action: str,
        description: str,
        agent: str,
        plan_id: str | None = None,
        task_id: str | None = None,
        tool_name: str | None = None,
        arguments_hash: str | None = None,
        arguments_json: str | None = None,
    ):
        item = {
            "id": str(uuid4()),
            "action": action,
            "description": description,
            "agent": agent,
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "plan_id": plan_id,
            "task_id": task_id,
            "tool_name": tool_name,
            "arguments_hash": arguments_hash,
            "arguments_json": arguments_json,
            "consumed_at": None,
        }

        with db.connect() as conn:
            conn.execute(
                """
                INSERT INTO approvals(
                    id, action, description, agent,
                    status, plan_id, task_id, tool_name,
                    arguments_hash, arguments_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item["id"],
                    action,
                    description,
                    agent,
                    "pending",
                    plan_id,
                    task_id,
                    tool_name,
                    arguments_hash,
                    arguments_json,
                ),
            )

        return item

    def create_tool_approval(
        self,
        tool_name: str,
        arguments_hash: str,
        arguments_json: str,
        description: str,
        agent: str = "execution_gateway",
    ):
        return self.create(
            action="execute_tool",
            description=description,
            agent=agent,
            tool_name=tool_name,
            arguments_hash=arguments_hash,
            arguments_json=arguments_json,
        )

    def list_pending(self):
        with db.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM approvals
                WHERE status='pending'
                ORDER BY created_at DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]

    def get(self, approval_id: str):
        with db.connect() as conn:
            row = conn.execute(
                "SELECT * FROM approvals WHERE id=?",
                (approval_id,),
            ).fetchone()

        return dict(row) if row else None

    def get_for_task(self, task_id: str):
        with db.connect() as conn:
            rows = conn.execute(
                """
                SELECT *
                FROM approvals
                WHERE task_id=?
                ORDER BY created_at DESC
                """,
                (task_id,),
            ).fetchall()

        return [dict(row) for row in rows]

    def decide(
        self,
        approval_id: str,
        decision: str,
        note: str | None = None,
    ):
        if decision not in {"approve", "reject"}:
            raise ValueError("Invalid approval decision")

        status = (
            "approved" if decision == "approve" else "rejected"
        )
        now = datetime.now(timezone.utc).isoformat()

        with db.connect() as conn:
            cursor = conn.execute(
                """
                UPDATE approvals
                SET status=?,
                    decided_at=?,
                    decision_note=?
                WHERE id=? AND status='pending'
                """,
                (status, now, note, approval_id),
            )

            if cursor.rowcount == 0:
                return None

            row = conn.execute(
                "SELECT * FROM approvals WHERE id=?",
                (approval_id,),
            ).fetchone()

        return dict(row)

    def consume_tool_approval(
        self,
        approval_id: str,
        tool_name: str,
        arguments_hash: str,
    ) -> bool:
        return db.consume_tool_approval(
            approval_id=approval_id,
            tool_name=tool_name,
            arguments_hash=arguments_hash,
        )


approval_store = ApprovalStore()
