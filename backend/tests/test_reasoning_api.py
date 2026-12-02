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
