"""Gnani calls: speech to text (Prisma) and text to speech (Timbre)."""
import io
import os
import time
import wave

import httpx
from dotenv import load_dotenv

from app.exceptions import InvalidAudioError, SpeechProviderError

load_dotenv()

STT_URL = "https://api.vachana.ai/stt/v3"
TTS_URL = "https://api.vachana.ai/api/v1/tts/inference"
TTS_VOICE = os.getenv("GNANI_TTS_VOICE", "Shivani")
MAX_TTS_CHARS = 300


def _post(url: str, **kwargs) -> httpx.Response:
    key = os.getenv("GNANI_API_KEY")
    if not key:
        raise SpeechProviderError("GNANI_API_KEY is missing in .env")
    try:
        resp = httpx.post(url, headers={"X-API-Key-ID": key}, timeout=30.0, **kwargs)
        if resp.status_code == 429:  # rate limited: wait, then try once more
            time.sleep(1.5)
            resp = httpx.post(url, headers={"X-API-Key-ID": key}, timeout=30.0, **kwargs)
    except httpx.HTTPError as exc:
        raise SpeechProviderError(f"Request failed: {exc}") from exc
    if resp.status_code != 200:
        raise SpeechProviderError(f"HTTP {resp.status_code}: {resp.text[:300]}")
    return resp


def _duration_seconds(wav_bytes: bytes) -> float:
    try:
        with wave.open(io.BytesIO(wav_bytes)) as wav:
            return wav.getnframes() / wav.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError) as exc:
        raise InvalidAudioError() from exc


def transcribe(wav_bytes: bytes) -> tuple[str, float]:
    """Returns (transcript, seconds of audio). The seconds are used for the cost estimate."""
    seconds = _duration_seconds(wav_bytes)
    resp = _post(
        STT_URL,
        files={"audio_file": ("speech.wav", wav_bytes, "audio/wav")},
        data={"language_code": "en-IN", "format": "verbatim"},
    )
    try:
        body = resp.json()
    except ValueError as exc:
        raise SpeechProviderError("Speech-to-text returned invalid JSON") from exc
    if not body.get("success", True):
        raise SpeechProviderError(f"Speech-to-text error: {str(body.get('error'))[:300]}")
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
        raise SpeechProviderError("Text-to-speech returned empty audio")
    return resp.content