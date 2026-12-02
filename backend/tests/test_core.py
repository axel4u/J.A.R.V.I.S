import asyncio
import os
import tempfile
import pytest
from fastapi.testclient import TestClient

# Use an isolated SQLite DB for this test process.
tmpdir = tempfile.mkdtemp(prefix="jarvis-test-")
os.environ["DATABASE_PATH"] = os.path.join(tmpdir, "test.db")
os.environ["OPENAI_API_KEY"] = ""
os.environ["DEFAULT_PROVIDER"] = "ollama"

from app.main import app
from app.agents.registry import route_agent
from app.core.approvals import approval_store
from app.core.orchestrator import orchestrator

client = TestClient(app)

class FakeProvider:
    name = "fake"
    async def generate(self, system_prompt, messages):
        assert "JARVIS" in system_prompt
        return "Test response from fake provider."

def test_health_and_agent_registry():
    assert client.get("/health").json()["status"] == "ok"
    agents = client.get("/api/v1/agents").json()["agents"]
    assert len(agents) == 6
    assert {a["id"] for a in agents} >= {"executive", "developer", "research", "communication", "academic", "monitoring"}

def test_agent_routing():
    assert route_agent("Debug my GitHub repository") == "developer"
    assert route_agent("Research five companies") == "research"
    assert route_agent("Help me prepare for my exam") == "academic"
    assert route_agent("Draft an email to recruiter") == "communication"

def test_side_effects_require_approval():
    response = client.post("/api/v1/chat", json={"message": "Send an email to the recruiter"})
    assert response.status_code == 200
    data = response.json()
    assert data["approval_required"] is True
    assert data["execution_status"] == "awaiting_approval"
    assert data["approval"]["status"] == "pending"

def test_approval_is_recorded_but_not_executed():
    pending = client.get("/api/v1/approvals").json()["approvals"]
    item = pending[0]
    response = client.post(
        f"/api/v1/approvals/{item['id']}/decision",
        json={"decision": "approve", "note": "Approved for future executor"},
    )
    assert response.status_code == 200
    assert response.json()["status"] == "approved"
    assert response.json()["execution"] == "not_executed"

def test_provider_router_local_only(monkeypatch):
    from app.config import Settings
    monkeypatch.setattr('app.providers.router.get_settings', lambda: Settings(_env_file=None, cloud_only=False, local_only=True))
    from app.providers.router import select_provider
    provider = select_provider(local_only=True)
    assert provider.name == "ollama"

def test_cloud_only_rejects_local_request(monkeypatch):
    from app.config import Settings
    from app.providers.router import select_provider
    monkeypatch.setattr('app.providers.router.get_settings', lambda: Settings(_env_file=None, cloud_only=True))
    with pytest.raises(RuntimeError):
        select_provider(local_only=True)

def test_provider_status_does_not_expose_key():
    data = client.get("/api/v1/providers").json()
    assert data["openai"]["configured"] is False
    assert "api_key" not in str(data).lower()

def test_chat_calls_provider(monkeypatch):
    async def fake_select(*args, **kwargs):
        return FakeProvider()
    monkeypatch.setattr("app.core.orchestrator.select_provider", lambda *a, **k: FakeProvider())
    result = asyncio.run(orchestrator.handle("Help me organize my priorities"))
    assert result["provider"] == "fake"
    assert result["reply"] == "Test response from fake provider."

def test_banglish_action_requires_approval_without_provider(monkeypatch):
    def forbidden_provider(*args, **kwargs):
        raise AssertionError("Provider must not run before approval")

    monkeypatch.setattr(
        "app.core.orchestrator.select_provider",
        forbidden_provider,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "email ta pathao"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["approval_required"] is True
    assert data["execution_status"] == "awaiting_approval"
    assert data["approval"]["status"] == "pending"
    assert data["provider"] == "approval_gate"


def test_hinglish_action_requires_approval_without_provider(monkeypatch):
    def forbidden_provider(*args, **kwargs):
        raise AssertionError("Provider must not run before approval")

    monkeypatch.setattr(
        "app.core.orchestrator.select_provider",
        forbidden_provider,
    )

    response = client.post(
        "/api/v1/chat",
        json={"message": "message bhej do"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["approval_required"] is True
    assert data["execution_status"] == "awaiting_approval"
    assert data["approval"]["status"] == "pending"
    assert data["provider"] == "approval_gate"
