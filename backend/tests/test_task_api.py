from fastapi.testclient import TestClient

from app.main import app
from app.api import routes


def test_simulation_endpoint(monkeypatch):
    async def simulate(message):
        return {"mode": "simulation_only", "plan": {"user_request": message}}

    monkeypatch.setattr(routes.task_service, "prepare_and_simulate", simulate)
    with TestClient(app) as client:
        response = client.post("/api/v1/tasks/simulate", json={"message": "Plan my day"})
    assert response.status_code == 200
    assert response.json()["mode"] == "simulation_only"
    assert response.json()["plan"]["user_request"] == "Plan my day"


def test_simulation_rejects_empty_message():
    with TestClient(app) as client:
        response = client.post("/api/v1/tasks/simulate", json={"message": ""})
    assert response.status_code == 422
