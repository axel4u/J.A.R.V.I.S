import httpx
import pytest
from app.config import Settings
from app.core import cloud_tts
from app.providers import cloud

@pytest.fixture(autouse=True)
def reset_budget():
    cloud._attempts.clear()
    yield
    cloud._attempts.clear()

async def test_invalid_length(monkeypatch):
    monkeypatch.setattr(cloud_tts, "get_settings", lambda: Settings(_env_file=None, groq_api_key="fake"))
    with pytest.raises(RuntimeError):
        await cloud_tts.synthesize("a"*201)
    assert not cloud._attempts

@pytest.mark.parametrize("status", [200, 429, 503])
async def test_speech_transport(monkeypatch, status):
    monkeypatch.setattr(cloud_tts, "get_settings", lambda: Settings(_env_file=None, groq_api_key="fake"))
    original = httpx.AsyncClient
    wav = b"RIFF" + bytes(4) + b"WAVE" + bytes(32)
    def handler(request):
        assert request.url.host == "api.groq.com"
        assert request.headers["authorization"] == "Bearer fake"
        assert b"canopylabs/orpheus-v1-english" in request.content
        return httpx.Response(status, content=wav)
    monkeypatch.setattr(cloud_tts.httpx, "AsyncClient", lambda **kw: original(transport=httpx.MockTransport(handler), **kw))
    if status == 200:
        assert await cloud_tts.synthesize("Hello") == wav
    else:
        with pytest.raises(RuntimeError, match="Speech unavailable"):
            await cloud_tts.synthesize("Hello")

def test_shared_budget():
    for _ in range(10):
        cloud.reserve_request()
    with pytest.raises(RuntimeError, match="limit"):
        cloud.reserve_request()
