from app.providers.cloud import reserve_request
import asyncio
import io
import re
import wave
import httpx
from app.config import get_settings
from app.core.speech import LANGUAGES, RATE


def transcription_fields(language: str) -> dict[str, str]:
    fields = {"model": "whisper-large-v3" if language in ("auto", "bengali") else "whisper-large-v3-turbo",
              "response_format": "verbose_json", "temperature": "0"}
    if LANGUAGES[language]:
        fields["language"] = LANGUAGES[language]
    if language == "bengali":
        fields["prompt"] = "বাংলা কথাবার্তা বাংলা লিপিতে লিখুন। নাম ও ইংরেজি শব্দ যথাযথ রাখুন।"
    return fields


async def transcribe_cloud(pcm: bytes, language: str):
    settings = get_settings()
    key = settings.groq_api_key.get_secret_value()
    if not key:
        raise RuntimeError("Groq is not configured")
    reserve_request()
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(RATE)
        audio.writeframes(pcm)
    fields = transcription_fields(language)
    try:
        async with asyncio.timeout(35):
            async with httpx.AsyncClient(timeout=30, trust_env=False, follow_redirects=False) as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/audio/transcriptions",
                    headers={"Authorization": "Bearer " + key},
                    data=fields, files={"file": ("recording.wav", buffer.getvalue(), "audio/wav")})
                response.raise_for_status()
                result = response.json()
        text = result["text"]
        detected = result.get("language", LANGUAGES[language] or "und")
        if not isinstance(text, str) or not isinstance(detected, str):
            raise ValueError("Invalid transcription")
        detected = {"english": "en", "hindi": "hi", "bengali": "bn"}.get(detected.lower(), detected.lower())
        if not re.fullmatch(r"[a-z]{2,3}", detected):
            detected = "und"
        return {"text": text.strip()[:8000], "language": detected, "local_only": False,
                "audio_persisted": False, "provider": "groq"}
    except (httpx.HTTPError, TimeoutError, ValueError, KeyError, TypeError, AttributeError):
        raise RuntimeError("Cloud transcription unavailable") from None
