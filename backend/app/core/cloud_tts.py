import asyncio
import httpx
from app.config import get_settings
from app.providers.cloud import reserve_request

async def synthesize(text: str) -> bytes:
    key = get_settings().groq_api_key.get_secret_value()
    if not key or not text.strip() or len(text) > 200:
        raise RuntimeError("Speech unavailable")
    reserve_request()
    try:
        async with asyncio.timeout(35):
            async with httpx.AsyncClient(timeout=30, trust_env=False, follow_redirects=False) as client:
                async with client.stream("POST", "https://api.groq.com/openai/v1/audio/speech",
                    headers={"Authorization": "Bearer " + key},
                    json={"model":"canopylabs/orpheus-v1-english","voice":"troy","input":text,"response_format":"wav"}) as response:
                    response.raise_for_status()
                    audio = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(audio)+len(chunk)>4_000_000:
                            raise RuntimeError("Audio exceeds limit")
                        audio.extend(chunk)
        if len(audio)<44 or audio[:4]!=b"RIFF" or audio[8:12]!=b"WAVE":
            raise RuntimeError("Invalid audio")
        return bytes(audio)
    except (httpx.HTTPError, TimeoutError):
        raise RuntimeError("Speech unavailable") from None
