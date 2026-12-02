from uuid import uuid4
from app.core.conversation_memory import load_context, record_turn, clear_history


def test_conversation_separation_and_deletion():
    a, b = str(uuid4()), str(uuid4())
    try:
        record_turn(a, "alpha", "reply a")
        record_turn(b, "beta", "reply b")
        assert [m["content"] for m in load_context(a)] == ["alpha", "reply a"]
        assert clear_history(a) == 2
        assert load_context(a) == []
        assert load_context(b)[0]["content"] == "beta"
    finally:
        clear_history(a)
        clear_history(b)


def test_context_message_limit():
    session = str(uuid4())
    try:
        for i in range(8):
            record_turn(session, str(i), "reply")
        context = load_context(session)
        assert len(context) == 12
        assert context[0]["content"] == "2"
    finally:
        clear_history(session)


def test_context_character_limit():
    session = str(uuid4())
    try:
        record_turn(session, "a" * 8000, "b" * 8000)
        record_turn(session, "new", "answer")
        assert sum(len(m["content"]) for m in load_context(session)) <= 16000
        assert load_context(session)[-1]["content"] == "answer"
    finally:
        clear_history(session)
