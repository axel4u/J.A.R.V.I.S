"""Local development conversation memory; not an authentication boundary."""
from uuid import uuid4
from app.core.database import db

MAX_CONTEXT_CHARS = 16000
MAX_MESSAGES = 12


def conversation_id(value=None):
    if value is None:
        return str(uuid4())
    if not isinstance(value, str) or not value.strip() or len(value) > 128:
        raise ValueError("Invalid conversation ID")
    return value


def load_context(session_id):
    remaining = MAX_CONTEXT_CHARS
    result = []
    for item in reversed(db.history(session_id, limit=MAX_MESSAGES)):
        if item["role"] not in {"user", "assistant"}:
            continue
        content = item["content"]
        if len(content) > remaining:
            break
        result.append({"role": item["role"], "content": content})
        remaining -= len(content)
    return list(reversed(result))


def record_turn(session_id, message, reply, provider=None):
    with db.connect() as connection:
        connection.executemany(
            "INSERT INTO messages(conversation_id, role, content, provider) VALUES (?, ?, ?, ?)",
            [(session_id, "user", message, None),
             (session_id, "assistant", reply, provider)],
        )


def clear_history(session_id):
    with db.connect() as connection:
        return connection.execute(
            "DELETE FROM messages WHERE conversation_id=?", (session_id,)
        ).rowcount
