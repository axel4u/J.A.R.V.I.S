from fastapi.testclient import TestClient
from app.main import app
from app.core.request_router import choose_mode
from app.core import cognitive_planner
from app.agents import executor
from app.core.task_planner import Task, TaskPlan
from uuid import uuid4


def test_route_question():
    assert choose_mode("What is Python?")["mode"] == "chat"


def test_route_research():
    assert choose_mode("Research three companies")["mode"] == "reason"


def test_route_action():
    assert choose_mode("Send an email")["mode"] == "chat"


def test_model_planning_api(monkeypatch):
    async def propose(message, provider, local_only):
        assert local_only
        return TaskPlan(str(uuid4()), message, [Task("a", "Explain Python", "academic")])
    class Provider:
        async def generate(self, instructions, messages):
            return "Mock explanation"
    monkeypatch.setattr(cognitive_planner, "propose_plan", propose)
    monkeypatch.setattr(executor, "select_provider", lambda *args: Provider())
    with TestClient(app) as client:
        response = client.post("/api/v1/chat", json={
            "message": "Research Python", "mode": "auto", "planner": "model",
            "local_only": True})
    assert response.status_code == 200
    assert response.json()["planner"] == "model"
    assert response.json()["tasks"][0]["result"] == "Mock explanation"


def test_invalid_model_plan_fails_closed(monkeypatch):
    async def propose(*args):
        raise ValueError("invalid")
    monkeypatch.setattr(cognitive_planner, "propose_plan", propose)
    with TestClient(app) as client:
        response = client.post("/api/v1/chat", json={
            "message": "Research Python", "mode": "reason", "planner": "model"})
    assert response.status_code == 503
