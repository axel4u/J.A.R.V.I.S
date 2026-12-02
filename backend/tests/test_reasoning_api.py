from fastapi.testclient import TestClient
from app.main import app
from app.agents import executor


def test_reasoning_api(monkeypatch):
    class Provider:
        async def generate(self, instructions, messages):
            return "Mock study material"

    monkeypatch.setattr(executor, "select_provider", lambda *args: Provider())
    with TestClient(app) as client:
        response = client.post("/api/v1/tasks/reason", json={
            "message": "Create a study plan", "local_only": True
        })
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "reasoning_only"
    assert body["tasks"]
    assert all(t["status"] == "completed" for t in body["tasks"])
    assert all(t["result"] == "Mock study material" for t in body["tasks"])


def test_reasoning_persists_results(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "app_env", "development")

    class Provider:
        async def generate(self, instructions, messages):
            return "Persisted output"

    monkeypatch.setattr(executor, "select_provider", lambda *args: Provider())
    with TestClient(app) as client:
        result = client.post("/api/v1/tasks/reason", json={
            "message": "Create a study plan", "local_only": True
        }).json()
        stored = client.get("/api/v1/tasks/" + result["plan_id"])
        assert stored.status_code == 200
        assert stored.json()["status"] == "completed"
        assert all(t["result"] == "Persisted output" for t in stored.json()["tasks"])


def test_chat_reason_mode_preserves_language(monkeypatch):
    from app.config import get_settings
    monkeypatch.setattr(get_settings(), "app_env", "development")
    prompts = []

    class Provider:
        async def generate(self, instructions, messages):
            prompts.append(instructions)
            return "Mock result"

    monkeypatch.setattr(executor, "select_provider", lambda *args: Provider())
    with TestClient(app) as client:
        response = client.post("/api/v1/chat", json={
            "message": "Create a study plan", "mode": "reason",
            "response_language": "bengali", "local_only": True
        })
    assert response.status_code == 200
    assert response.json()["mode"] == "reasoning_only"
    assert prompts and all("Reply in natural conversational Bengali" in p for p in prompts)


def test_chat_rejects_invalid_mode():
    with TestClient(app) as client:
        response = client.post("/api/v1/chat", json={
            "message": "Hello", "mode": "unknown"
        })
    assert response.status_code == 422
