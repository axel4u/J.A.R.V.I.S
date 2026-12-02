import asyncio
import os
from fastapi import APIRouter, HTTPException, Request
from app.core import speech
from app.config import get_settings
from app.core.cloud_speech import transcribe_cloud

router = APIRouter(prefix="/api/v1/voice")
_lock = asyncio.Lock()

@router.post("/transcribe")
async def transcribe(request: Request, language: str = "auto"):
    cloud = get_settings().cloud_only
    if cloud and (get_settings().local_only or os.environ.get("JARVIS_CLOUD_VOICE_ENABLED") != "1" or request.headers.get("x-jarvis-cloud-consent") != "1"):
        raise HTTPException(403, "Cloud transcription requires explicit consent and configuration")
    if not cloud and os.environ.get("JARVIS_VOICE_ENABLED") != "1":
        raise HTTPException(403, "Local transcription is disabled")
    if request.headers.get("origin") not in (None, "http://localhost:3000", "http://127.0.0.1:3000", "http://tauri.localhost"):
        raise HTTPException(403, "Origin not allowed")
    if request.headers.get("content-type", "").split(";")[0].strip().lower() != "audio/wav":
        raise HTTPException(415, "Expected audio/wav")
    if language not in speech.LANGUAGES:
        raise HTTPException(422, "Unsupported language")
    if _lock.locked():
        raise HTTPException(429, "Transcription already running")
    async with _lock:
        data = bytearray()
        try:
            async with asyncio.timeout(15):
                async for chunk in request.stream():
                    if len(data) + len(chunk) > speech.MAX_BYTES:
                        raise HTTPException(413, "Audio exceeds size limit")
                    data.extend(chunk)
        except TimeoutError:
            raise HTTPException(408, "Audio upload timed out")
        try:
            pcm = speech.decode_audio(data)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc
        finally:
            data.clear()
        if cloud:
            try:
                return await transcribe_cloud(pcm, language)
            except RuntimeError:
                raise HTTPException(503, "Cloud transcription unavailable") from None
        worker = asyncio.create_task(asyncio.to_thread(speech.transcribe, pcm, language))
        try:
            return await asyncio.shield(worker)
        except asyncio.CancelledError:
            # Retain the concurrency lock until native inference finishes.
            await asyncio.gather(worker, return_exceptions=True)
            raise
        except Exception:
            raise HTTPException(503, "Local transcription unavailable") from None


from pydantic import BaseModel, Field
from fastapi.responses import Response
from app.core.cloud_tts import synthesize

class SpeechRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200)
    language: str = Field(pattern="^en$")
    cloud_consent: bool = False

@router.post("/speak")
async def speak(body: SpeechRequest, request: Request):
    if get_settings().local_only or os.environ.get("JARVIS_CLOUD_TTS_ENABLED") != "1" or not body.cloud_consent:
        raise HTTPException(403, "Cloud speech disabled or consent missing")
    if request.headers.get("origin") not in (None, "http://localhost:3000", "http://127.0.0.1:3000", "http://tauri.localhost"):
        raise HTTPException(403, "Origin not allowed")
    if any("\u0900" <= c <= "\u09ff" for c in body.text):
        raise HTTPException(422, "Hindi and Bengali scripts are not supported")
    try:
        audio = await synthesize(body.text)
    except RuntimeError:
        raise HTTPException(503, "Cloud speech unavailable") from None
    return Response(audio, media_type="audio/wav", headers={"Cache-Control":"no-store"})
