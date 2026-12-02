import json
import pytest
from app.core import code_review

@pytest.mark.asyncio
async def test_review_local_only(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    (tmp_path / "main.py").write_text("print(1)", encoding="utf-8")
    class Provider:
        async def generate(self, prompt, messages):
            assert json.loads(messages[0]["content"])["source"] == "print(1)"
            return "Mock review"
    def select(requested, local_only):
        assert requested == "ollama" and local_only is True
        return Provider()
    monkeypatch.setattr(code_review, "select_provider", select)
    result = await code_review.review_file("main.py", "Explain")
    assert result["review"] == "Mock review"
    assert result["tests_executed"] is False

@pytest.mark.asyncio
async def test_review_rejects_hidden_file(monkeypatch, tmp_path):
    monkeypatch.setenv("JARVIS_WORKSPACE_ROOT", str(tmp_path))
    (tmp_path / ".env").write_text("secret", encoding="utf-8")
    with pytest.raises(ValueError):
        await code_review.review_file(".env", "Explain")
