import httpx
import pytest
from app.config import Settings
from app.core import cloud_speech


@pytest.mark.parametrize("status", [200, 429, 503])
async def test_cloud_transcription(monkeypatch, status):
    monkeypatch.setattr(cloud_speech, "get_settings", lambda: Settings(_env_file=None, groq_api_key="fake-key"))
    original = httpx.AsyncClient
    def handler(request):
        assert request.url.host == "api.groq.com"
        assert request.headers["authorization"] == "Bearer fake-key"
        assert b"whisper-large-v3-turbo" in request.content
        assert b"RIFF" in request.content
        return httpx.Response(status, json={"text": "hello", "language": "english"})
    monkeypatch.setattr(cloud_speech.httpx, "AsyncClient", lambda **kwargs: original(transport=httpx.MockTransport(handler), **kwargs))
    if status == 200:
        result = await cloud_speech.transcribe_cloud(b"\x00\x00" * 160, "english")
        assert result["text"] == "hello"
        assert result["language"] == "en"
        assert result["local_only"] is False
    else:
        with pytest.raises(RuntimeError, match="Cloud transcription unavailable"):
            await cloud_speech.transcribe_cloud(b"\x00\x00" * 160, "english")
