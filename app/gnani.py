"""Gnani calls: speech to text (Prisma) and text to speech (Timbre)."""
import io
import os
import time
import wave

import httpx
from dotenv import load_dotenv

load_dotenv()

STT_URL = "https://api.vachana.ai/stt/v3"
TTS_URL = "https://api.vachana.ai/api/v1/tts/inference"
TTS_VOICE = os.getenv("GNANI_TTS_VOICE", "Shivani")
MAX_TTS_CHARS = 300


class GnaniError(Exception):
    pass


def _post(url: str, **kwargs) -> httpx.Response:
    key = os.getenv("GNANI_API_KEY")
    if not key:
        raise GnaniError("GNANI_API_KEY is missing in .env")
    try:
        for attempt in (1, 2):
            resp = httpx.post(url, headers={"X-API-Key-ID": key}, timeout=30.0, **kwargs)
            if resp.status_code != 429 or attempt == 2:
                break
            time.sleep(1.5)  # rate limited: wait, then try once more
    except httpx.HTTPError as exc:
        raise GnaniError(f"Gnani request failed: {exc}") from exc
    if resp.status_code != 200:
        raise GnaniError(f"Gnani HTTP {resp.status_code}: {resp.text[:300]}")
    return resp


def transcribe(wav_bytes: bytes) -> tuple[str, float]:
    """Returns (transcript, seconds of audio). The seconds are used for the cost estimate."""
    try:
        with wave.open(io.BytesIO(wav_bytes)) as w:
            seconds = w.getnframes() / w.getframerate()
    except (wave.Error, EOFError) as exc:
        raise GnaniError("Audio must be a WAV file") from exc

    resp = _post(
        STT_URL,
        files={"audio_file": ("speech.wav", wav_bytes, "audio/wav")},
        data={"language_code": "en-IN", "format": "verbatim"},
    )
    body = resp.json()
    if not body.get("success", True):
        raise GnaniError(f"STT error: {str(body.get('error'))[:300]}")
    return str(body.get("transcript", "")).strip(), seconds


def synthesize(text: str) -> bytes:
    """Returns WAV audio of the text."""
    payload = {
        "text": text[:MAX_TTS_CHARS],
        "voice": TTS_VOICE,
        "model": "timbre-v3.0",
        "language": "en-IN",
        "speed": 1.0,
        "audio_config": {
            "sample_rate": 24000,
            "num_channels": 1,
            "sample_width": 2,
            "encoding": "linear_pcm",
            "container": "wav",
        },
    }
    resp = _post(TTS_URL, json=payload)
    if not resp.content:
        raise GnaniError("TTS returned empty audio")
    return resp.content