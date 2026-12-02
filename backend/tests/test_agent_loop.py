import json
import pytest
from app.core import agent_loop


def mock_provider(monkeypatch, steps):
    responses = iter(steps)
    class Provider:
        async def generate(self, instructions, history):
            return json.dumps(next(responses))
    monkeypatch.setattr(agent_loop, "select_provider", lambda *args: Provider())


@pytest.mark.asyncio
async def test_tool_then_answer(monkeypatch):
    mock_provider(monkeypatch, [
        {"action": "tool", "tool_name": "text_statistics", "arguments": {"text": "hello world"}},
        {"action": "answer", "answer": "Two words."},
    ])
    result = await agent_loop.run_agent_loop("Count words", local_only=True)
    assert result["tool_calls"][0]["result"]["words"] == 2
    assert result["reply"] == "Two words."


@pytest.mark.asyncio
async def test_unknown_tool_rejected(monkeypatch):
    mock_provider(monkeypatch, [{"action": "tool", "tool_name": "send_email"}])
    with pytest.raises(ValueError, match="not allowed"):
        await agent_loop.run_agent_loop("Send email")


@pytest.mark.asyncio
async def test_loop_limit(monkeypatch):
    mock_provider(monkeypatch, [{"action": "tool", "tool_name": "utc_time"}] * 4)
    with pytest.raises(ValueError, match="limit"):
        await agent_loop.run_agent_loop("Check time")
