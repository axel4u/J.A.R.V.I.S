import pytest
from app.config import Settings
from app.providers import cloud, router


@pytest.fixture
def settings(monkeypatch):
    s = Settings(_env_file=None, cloud_only=True, local_only=False,
                 default_provider="auto", groq_api_key="test-groq",
                 gemini_api_key="test-gemini", cloud_fallback_enabled=False)
    monkeypatch.setattr(router, "get_settings", lambda: s)
    monkeypatch.setattr(cloud, "get_settings", lambda: s)
    return s


def test_cloud_routing(settings):
    assert router.select_provider("groq").name == "groq"
    assert router.select_provider("gemini").name == "gemini"
    for name in ("ollama", "openai"):
        with pytest.raises(RuntimeError):
            router.select_provider(name)
    with pytest.raises(RuntimeError):
        router.select_provider("auto", local_only=True)


async def test_status_no_secrets(settings):
    status = await router.provider_status()
    assert status["groq"]["configured"]
    assert status["gemini"]["configured"]
    assert "test-groq" not in repr(status)
    assert "test-gemini" not in repr(settings)


@pytest.mark.parametrize("enabled,status,expected", [(True,503,True),(False,503,False),(True,401,False),(True,429,True)])
async def test_fallback(settings, monkeypatch, enabled, status, expected):
    settings.cloud_fallback_enabled = enabled
    calls = []
    async def generate(self, system, messages):
        calls.append(self.name)
        if self.name == "groq":
            raise cloud.CloudError("groq", status)
        return "ok"
    monkeypatch.setattr(cloud.CloudProvider, "generate", generate)
    provider = router.select_provider("auto")
    if expected:
        assert await provider.generate("system", []) == "ok"
        assert provider.name == "gemini"
        assert calls == ["groq", "gemini"]
    else:
        with pytest.raises(cloud.CloudError):
            await provider.generate("system", [])
        assert calls == ["groq"]
