from fastapi.testclient import TestClient
from app.main import app
from app.api import routes


def test_tool_discovery_and_execution(monkeypatch):
    monkeypatch.setattr(routes.get_settings(), "app_env", "development")
    with TestClient(app) as client:
        tools = client.get("/api/v1/tools")
        assert tools.status_code == 200
        assert "text_statistics" in {t["name"] for t in tools.json()["tools"]}
        result = client.post("/api/v1/tools/text_statistics/invoke",
                             json={"arguments": {"text": "hello world"}})
        assert result.status_code == 200
        assert result.json()["status"] == "completed"
        assert result.json()["result"]["words"] == 2
        invalid = client.post("/api/v1/tools/text_statistics/invoke",
                              json={"arguments": {"text": 123}})
        assert invalid.status_code == 422


def test_tools_disabled_outside_development(monkeypatch):
    monkeypatch.setattr(routes.get_settings(), "app_env", "production")
    with TestClient(app) as client:
        assert client.get("/api/v1/tools").status_code == 403
        assert client.post("/api/v1/tools/utc_time/invoke", json={}).status_code == 403


def test_production_boundary(monkeypatch):
    monkeypatch.setattr(routes.get_settings(), "app_env", "production")
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/approvals").status_code == 403
        assert client.post("/api/v1/chat", json={"message": "Hello"}).status_code == 403
