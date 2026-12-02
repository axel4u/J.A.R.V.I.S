import io
import wave
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core import speech

@pytest.fixture(autouse=True)
def legacy_voice_settings(monkeypatch):
    from app.config import Settings
    monkeypatch.setattr('app.api.voice.get_settings', lambda: Settings(_env_file=None, cloud_only=False, local_only=True))

def wav(frames=160, rate=16000, channels=1):
    output = io.BytesIO()
    with wave.open(output, "wb") as f:
        f.setnchannels(channels)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(bytes(frames * channels * 2))
    return output.getvalue()

@pytest.mark.parametrize("data", [b"bad", wav(0), wav(rate=8000), wav(channels=2), wav(480001), wav()[:-2]])
def test_invalid_audio(data):
    with pytest.raises(ValueError):
        speech.decode_audio(data)

def test_valid_audio():
    assert speech.decode_audio(wav()) == bytes(320)

def test_size_limit():
    with pytest.raises(ValueError):
        speech.decode_audio(bytes(speech.MAX_BYTES + 1))

def test_disabled(monkeypatch):
    monkeypatch.delenv("JARVIS_VOICE_ENABLED", raising=False)
    with TestClient(app) as client:
        assert client.post("/api/v1/voice/transcribe", content=wav(), headers={"content-type":"audio/wav"}).status_code == 403

@pytest.mark.parametrize("language", ["auto", "english", "hindi", "bengali"])
def test_transcription_contract(monkeypatch, language):
    monkeypatch.setenv("JARVIS_VOICE_ENABLED", "1")
    def fake(pcm, selected):
        assert pcm == bytes(320)
        assert selected == language
        return {"text":"test", "language":"en", "local_only":True, "audio_persisted":False}
    monkeypatch.setattr(speech, "transcribe", fake)
    with TestClient(app) as client:
        response = client.post("/api/v1/voice/transcribe", params={"language":language}, content=wav(), headers={"content-type":"audio/wav"})
        assert response.status_code == 200
        assert response.json()["local_only"] is True

def test_request_guards(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_ENABLED", "1")
    with TestClient(app) as client:
        url = "/api/v1/voice/transcribe"
        headers = {"content-type":"audio/wav"}
        assert client.post(url, content=wav()).status_code == 415
        assert client.post(url, params={"language":"unknown"}, content=wav(), headers=headers).status_code == 422
        assert client.post(url, content=wav(), headers={**headers,"origin":"https://example.com"}).status_code == 403
        assert client.post(url, content=bytes(speech.MAX_BYTES+1), headers=headers).status_code == 413
        assert client.post(url, content=b"bad", headers=headers).status_code == 422

def test_model_failure(monkeypatch):
    monkeypatch.setenv("JARVIS_VOICE_ENABLED", "1")
    def fail(*args):
        raise RuntimeError("private path")
    monkeypatch.setattr(speech, "transcribe", fail)
    with TestClient(app) as client:
        response = client.post("/api/v1/voice/transcribe", content=wav(), headers={"content-type":"audio/wav"})
        assert response.status_code == 503
        assert "private path" not in response.text


def test_cloud_voice_requires_consent(monkeypatch):
    from app.config import Settings
    monkeypatch.setattr('app.api.voice.get_settings', lambda: Settings(_env_file=None, cloud_only=True, local_only=False))
    monkeypatch.setenv("JARVIS_CLOUD_VOICE_ENABLED", "1")
    async def forbidden(*args):
        raise AssertionError("Cloud must not be called without consent")
    monkeypatch.setattr('app.api.voice.transcribe_cloud', forbidden)
    with TestClient(app) as client:
        assert client.post("/api/v1/voice/transcribe", content=wav(), headers={"content-type":"audio/wav"}).status_code == 403

def test_cloud_voice_with_consent(monkeypatch):
    from app.config import Settings
    monkeypatch.setattr('app.api.voice.get_settings', lambda: Settings(_env_file=None, cloud_only=True, local_only=False))
    monkeypatch.setenv("JARVIS_CLOUD_VOICE_ENABLED", "1")
    async def fake(pcm, language):
        assert pcm == bytes(320)
        return {"text":"test","language":"en","local_only":False,"audio_persisted":False,"provider":"groq"}
    monkeypatch.setattr('app.api.voice.transcribe_cloud', fake)
    with TestClient(app) as client:
        result = client.post("/api/v1/voice/transcribe", content=wav(), headers={"content-type":"audio/wav","x-jarvis-cloud-consent":"1"})
        assert result.status_code == 200
        assert result.json()["provider"] == "groq"
