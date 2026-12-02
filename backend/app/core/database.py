
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from app.config import get_settings


class Database:
    def __init__(self):
        self.path = get_settings().database_path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self):
        connection = sqlite3.connect(
            self.path,
            timeout=10,
        )
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def initialize(self):
        with self.connect() as db:
            db.executescript("""
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    agent TEXT,
                    provider TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE INDEX IF NOT EXISTS idx_messages_conversation
                ON messages(conversation_id, id);

                CREATE TABLE IF NOT EXISTS task_plans (
                    plan_id TEXT PRIMARY KEY,
                    user_request TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );

                CREATE TABLE IF NOT EXISTS tasks (
                    task_id TEXT NOT NULL,
                    plan_id TEXT NOT NULL,
                    description TEXT NOT NULL,
                    agent TEXT NOT NULL,
                    dependencies TEXT NOT NULL DEFAULT '[]',
                    priority INTEGER NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'pending',
                    requires_approval INTEGER NOT NULL DEFAULT 0,
                    result TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (plan_id, task_id),
                    FOREIGN KEY(plan_id)
                        REFERENCES task_plans(plan_id)
                        ON DELETE CASCADE
                );

                CREATE INDEX IF NOT EXISTS idx_tasks_plan
                ON tasks(plan_id);

                CREATE INDEX IF NOT EXISTS idx_tasks_status
                ON tasks(status);

                CREATE TABLE IF NOT EXISTS approvals (
                    id TEXT PRIMARY KEY,
                    action TEXT NOT NULL,
                    description TEXT NOT NULL,
                    agent TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    decided_at TEXT,
                    decision_note TEXT,
                    tool_name TEXT,
                    arguments_hash TEXT,
                    arguments_json TEXT,
                    consumed_at TEXT
                );

                CREATE TABLE IF NOT EXISTS tool_execution_audit (
                    execution_id TEXT PRIMARY KEY,
                    tool_name TEXT NOT NULL,
                    arguments_json TEXT NOT NULL,
                    risk TEXT NOT NULL,
                    permission_status TEXT NOT NULL,
                    execution_status TEXT NOT NULL,
                    approval_id TEXT,
                    result_json TEXT,
                    error TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    completed_at TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_tool_audit_tool
                ON tool_execution_audit(tool_name);

                CREATE INDEX IF NOT EXISTS idx_tool_audit_created
                ON tool_execution_audit(created_at);
            """)

            # -------------------------------------------------
            # Approval table migrations.
            # Supports databases created by earlier versions.
            # -------------------------------------------------

            approval_columns = {
                row["name"]
                for row in db.execute(
                    "PRAGMA table_info(approvals)"
                ).fetchall()
            }

            approval_migrations = {
                "plan_id": "TEXT",
                "task_id": "TEXT",
                "tool_name": "TEXT",
                "arguments_hash": "TEXT",
                "arguments_json": "TEXT",
                "consumed_at": "TEXT",
            }

            for column_name, column_type in approval_migrations.items():
                if column_name not in approval_columns:
                    db.execute(
                        f"ALTER TABLE approvals "
                        f"ADD COLUMN {column_name} {column_type}"
                    )

            # -------------------------------------------------
            # Task table migration.
            # Changes old task_id-only keys to composite keys.
            # -------------------------------------------------

            task_info = db.execute(
                "PRAGMA table_info(tasks)"
            ).fetchall()

            primary_key_columns = [
                row["name"]
                for row in sorted(
                    task_info,
                    key=lambda item: item["pk"],
                )
                if row["pk"] > 0
            ]

            if primary_key_columns != ["plan_id", "task_id"]:
                db.execute(
                    "DROP INDEX IF EXISTS idx_tasks_plan"
                )
                db.execute(
                    "DROP INDEX IF EXISTS idx_tasks_status"
                )

                db.execute(
                    "ALTER TABLE tasks RENAME TO tasks_old"
                )

                db.execute("""
                    CREATE TABLE tasks (
                        task_id TEXT NOT NULL,
                        plan_id TEXT NOT NULL,
                        description TEXT NOT NULL,
                        agent TEXT NOT NULL,
                        dependencies TEXT NOT NULL DEFAULT '[]',
                        priority INTEGER NOT NULL DEFAULT 0,
                        status TEXT NOT NULL DEFAULT 'pending',
                        requires_approval INTEGER NOT NULL DEFAULT 0,
                        result TEXT,
                        error TEXT,
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        PRIMARY KEY (plan_id, task_id),
                        FOREIGN KEY(plan_id)
                            REFERENCES task_plans(plan_id)
                            ON DELETE CASCADE
                    )
                """)

                db.execute("""
                    INSERT INTO tasks (
                        task_id,
                        plan_id,
                        description,
                        agent,
                        dependencies,
                        priority,
                        status,
                        requires_approval,
                        result,
                        error,
                        created_at,
                        updated_at
                    )
                    SELECT
                        task_id,
                        plan_id,
                        description,
                        agent,
                        dependencies,
                        priority,
                        status,
                        requires_approval,
                        result,
                        error,
                        created_at,
                        updated_at
                    FROM tasks_old
                """)

                db.execute("DROP TABLE tasks_old")

            # -------------------------------------------------
            # Indexes.
            # -------------------------------------------------

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_plan
                ON tasks(plan_id)
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_tasks_status
                ON tasks(status)
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_approvals_task
                ON approvals(task_id)
            """)

            db.execute("""
                CREATE INDEX IF NOT EXISTS idx_approvals_tool
                ON approvals(tool_name)
            """)

    # =========================================================
    # MESSAGES
    # =========================================================

    def add_message(
        self,
        conversation_id,
        role,
        content,
        agent=None,
        provider=None,
    ):
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO messages(
                    conversation_id,
                    role,
                    content,
                    agent,
                    provider
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    conversation_id,
                    role,
                    content,
                    agent,
                    provider,
                ),
            )

    def history(self, conversation_id, limit=12):
        with self.connect() as db:
            rows = db.execute(
                """
                SELECT role, content
                FROM messages
                WHERE conversation_id=?
                ORDER BY id DESC
                LIMIT ?
                """,
                (conversation_id, limit),
            ).fetchall()

        return [
            dict(row)
            for row in reversed(rows)
        ]

    # =========================================================
    # TASK PLANS
    # =========================================================

    def save_task_plan(
        self,
        plan_id,
        user_request,
        status="pending",
    ):
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO task_plans(
                    plan_id,
                    user_request,
                    status
                )
                VALUES (?, ?, ?)
                """,
                (
                    plan_id,
                    user_request,
                    status,
                ),
            )

    def recover_interrupted_plans(self):
        """Offline maintenance only: stop every API worker before calling."""
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            connection.execute(
                """UPDATE tasks SET status='failed',
                   error='Interrupted execution; manual review required',
                   updated_at=CURRENT_TIMESTAMP
                   WHERE plan_id IN (SELECT plan_id FROM task_plans WHERE status='running')
                   AND status IN ('running', 'pending', 'ready', 'waiting_approval')"""
            )
            cursor = connection.execute(
                """UPDATE task_plans SET status='failed', updated_at=CURRENT_TIMESTAMP
                   WHERE status='running'"""
            )
            return cursor.rowcount

    def claim_simulation_resume(self, plan_id, expected_status, approval_id, task_id):
        """Atomically claim a plan before resuming a verified simulation approval."""
        with self.connect() as connection:
            cursor = connection.execute(
                """UPDATE task_plans SET status='running', updated_at=CURRENT_TIMESTAMP
                   WHERE plan_id=? AND status=? AND status!='running'
                   AND EXISTS (SELECT 1 FROM approvals WHERE id=?
                       AND plan_id=? AND task_id=? AND action='review_task'
                       AND status='approved')
                   AND EXISTS (SELECT 1 FROM tasks WHERE plan_id=?
                       AND task_id=? AND status='waiting_approval')""",
                (plan_id, expected_status, approval_id, plan_id, task_id,
                 plan_id, task_id),
            )
            return cursor.rowcount == 1

    def update_plan_status(self, plan_id, status):
        with self.connect() as db:
            db.execute(
                """
                UPDATE task_plans
                SET status=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE plan_id=?
                """,
                (status, plan_id),
            )

    def get_task_plan(self, plan_id):
        with self.connect() as db:
            plan = db.execute(
                """
                SELECT *
                FROM task_plans
                WHERE plan_id=?
                """,
                (plan_id,),
            ).fetchone()

            if plan is None:
                return None

            tasks = db.execute(
                """
                SELECT *
                FROM tasks
                WHERE plan_id=?
                ORDER BY created_at, task_id
                """,
                (plan_id,),
            ).fetchall()

        result = dict(plan)
        result["tasks"] = []

        for task in tasks:
            item = dict(task)

            item["dependencies"] = json.loads(
                item["dependencies"]
            )

            item["requires_approval"] = bool(
                item["requires_approval"]
            )

            result["tasks"].append(item)

        return result

    # =========================================================
    # TASKS
    # =========================================================

    def save_task(self, task):
        with self.connect() as db:
            db.execute(
                """
                INSERT INTO tasks(
                    task_id,
                    plan_id,
                    description,
                    agent,
                    dependencies,
                    priority,
                    status,
                    requires_approval,
                    result,
                    error
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    task["task_id"],
                    task["plan_id"],
                    task["description"],
                    task["agent"],
                    json.dumps(
                        task.get("dependencies", [])
                    ),
                    task.get("priority", 0),
                    task.get("status", "pending"),
                    int(
                        task.get("requires_approval", False)
                    ),
                    task.get("result"),
                    task.get("error"),
                ),
            )

    def update_task(
        self,
        task_id,
        status,
        result=None,
        error=None,
        plan_id=None,
    ):
        if plan_id is None:
            raise ValueError(
                "plan_id is required to update a task safely"
            )

        with self.connect() as db:
            db.execute(
                """
                UPDATE tasks
                SET status=?,
                    result=?,
                    error=?,
                    updated_at=CURRENT_TIMESTAMP
                WHERE task_id=? AND plan_id=?
                """,
                (
                    status,
                    result,
                    error,
                    task_id,
                    plan_id,
                ),
            )

    def get_task(self, task_id, plan_id=None):
        with self.connect() as db:
            if plan_id is None:
                rows = db.execute(
                    """
                    SELECT *
                    FROM tasks
                    WHERE task_id=?
                    """,
                    (task_id,),
                ).fetchall()

                if len(rows) != 1:
                    return None

                row = rows[0]

            else:
                row = db.execute(
                    """
                    SELECT *
                    FROM tasks
                    WHERE task_id=? AND plan_id=?
                    """,
                    (task_id, plan_id),
                ).fetchone()

        if row is None:
            return None

        item = dict(row)

        item["dependencies"] = json.loads(
            item["dependencies"]
        )

        item["requires_approval"] = bool(
            item["requires_approval"]
        )

        return item

    # =========================================================
    # TOOL APPROVAL CONSUMPTION
    # =========================================================

    def consume_tool_approval(
        self,
        approval_id: str,
        tool_name: str,
        arguments_hash: str,
    ) -> bool:
        """
        Atomically consume a matching approved tool request.

        A successful call changes consumed_at exactly once.
        Concurrent requests cannot both consume the same approval.
        """

        with self.connect() as db:
            cursor = db.execute(
                """
                UPDATE approvals
                SET consumed_at=CURRENT_TIMESTAMP
                WHERE id=?
                  AND status='approved'
                  AND tool_name=?
                  AND arguments_hash=?
                  AND consumed_at IS NULL
                """,
                (
                    approval_id,
                    tool_name,
                    arguments_hash,
                ),
            )

            return cursor.rowcount == 1

    # =========================================================
    # TOOL EXECUTION AUDIT
    # =========================================================

    def save_tool_audit(
        self,
        execution_id: str,
        tool_name: str,
        arguments_json: str,
        risk: str,
        permission_status: str,
        execution_status: str,
        approval_id: str | None = None,
    ):
        """
        Persist the start or initial state of a tool invocation.
        """

        with self.connect() as db:
            db.execute(
                """
                INSERT INTO tool_execution_audit(
                    execution_id,
                    tool_name,
                    arguments_json,
                    risk,
                    permission_status,
                    execution_status,
                    approval_id
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    execution_id,
                    tool_name,
                    arguments_json,
                    risk,
                    permission_status,
                    execution_status,
                    approval_id,
                ),
            )

    def complete_tool_audit(
        self,
        execution_id: str,
        execution_status: str,
        result_json: str | None = None,
        error: str | None = None,
    ) -> bool:
        """
        Update an execution audit record after dispatch.
        """

        with self.connect() as db:
            cursor = db.execute(
                """
                UPDATE tool_execution_audit
                SET execution_status=?,
                    result_json=?,
                    error=?,
                    completed_at=CURRENT_TIMESTAMP
                WHERE execution_id=?
                """,
                (
                    execution_status,
                    result_json,
                    error,
                    execution_id,
                ),
            )

            return cursor.rowcount == 1

    def get_tool_audit(
        self,
        execution_id: str,
    ) -> dict[str, Any] | None:
        with self.connect() as db:
            row = db.execute(
                """
                SELECT *
                FROM tool_execution_audit
                WHERE execution_id=?
                """,
                (execution_id,),
            ).fetchone()

        return dict(row) if row else None

    def list_tool_audits(
        self,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        if not isinstance(limit, int) or limit < 1 or limit > 500:
            raise ValueError(
                "Audit limit must be between 1 and 500."
            )

        with self.connect() as db:
            rows = db.execute(
                """
                SELECT *
                FROM tool_execution_audit
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()

        return [
            dict(row)
            for row in rows
        ]


db = Database()
