"""Local, bounded PCM transcription. No automatic model downloads."""
import io
import os
import wave
from pathlib import Path
from functools import lru_cache

MAX_SECONDS = 30
RATE = 16000
MAX_BYTES = RATE * 2 * MAX_SECONDS + 4096
LANGUAGES = {"auto": None, "english": "en", "hindi": "hi", "bengali": "bn"}

def decode_audio(data: bytes):
    if len(data) > MAX_BYTES:
        raise ValueError("Audio exceeds size limit")
    try:
        with wave.open(io.BytesIO(data), "rb") as audio:
            frames = audio.getnframes()
            if (audio.getnchannels(), audio.getsampwidth(), audio.getframerate(), audio.getcomptype()) != (1, 2, RATE, "NONE"):
                raise ValueError("Expected mono 16-bit PCM WAV at 16000 Hz")
            if not 0 < frames <= RATE * MAX_SECONDS:
                raise ValueError("Audio must be between zero and 30 seconds")
            pcm = audio.readframes(frames)
            if len(pcm) != frames * 2:
                raise ValueError("Truncated audio")
            return pcm
    except (wave.Error, EOFError) as exc:
        raise ValueError("Invalid WAV audio") from exc

@lru_cache(maxsize=1)
def load_model():
    directory = os.environ.get("JARVIS_WHISPER_MODEL_DIR", "")
    if not directory or not Path(directory).is_dir():
        raise RuntimeError("Local Whisper model directory is not configured")
    from faster_whisper import WhisperModel
    return WhisperModel(directory, device="cpu", compute_type="int8", local_files_only=True, cpu_threads=2, num_workers=1)

def transcribe(pcm: bytes, language: str):
    import numpy as np
    samples = np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0
    segments, info = load_model().transcribe(samples, language=LANGUAGES[language], beam_size=1, condition_on_previous_text=False, vad_filter=True)
    text = " ".join(segment.text.strip() for segment in segments).strip()[:8000]
    return {"text": text, "language": info.language, "local_only": True, "audio_persisted": False}
