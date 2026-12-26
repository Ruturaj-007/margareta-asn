"""Turns each app error into a clean JSON reply. main.py registers them all with one call."""
import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.exceptions import (
    AudioTooLargeError, EmptySessionError, InvalidAudioError,
    LLMProviderError, SpeechProviderError,
)

log = logging.getLogger("margaret")


def _error(status_code: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": error, "message": message})


async def speech_provider_handler(req: Request, exc: SpeechProviderError):
    log.error("Speech provider failed: %s", exc.reason)
    return _error(502, "speech_provider_error", "The voice service failed. Please try again.")


async def llm_provider_handler(req: Request, exc: LLMProviderError):
    log.error("LLM provider failed: %s", exc.reason)
    return _error(502, "llm_provider_error", "Margaret could not reply. Please try again.")


async def invalid_audio_handler(req: Request, exc: InvalidAudioError):
    return _error(400, "invalid_audio", exc.message)


async def audio_too_large_handler(req: Request, exc: AudioTooLargeError):
    return _error(413, "audio_too_large", exc.message)


async def empty_session_handler(req: Request, exc: EmptySessionError):
    return _error(400, "empty_session", exc.message)


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(SpeechProviderError, speech_provider_handler)
    app.add_exception_handler(LLMProviderError, llm_provider_handler)
    app.add_exception_handler(InvalidAudioError, invalid_audio_handler)
    app.add_exception_handler(AudioTooLargeError, audio_too_large_handler)
    app.add_exception_handler(EmptySessionError, empty_session_handler)