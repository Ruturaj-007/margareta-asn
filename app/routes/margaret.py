"""API endpoints. Stateless: the browser sends the history and trust with every request."""
import base64
import logging
from typing import Annotated

from fastapi import APIRouter, File, Form, UploadFile
from pydantic import Json

from app.exceptions import AudioTooLargeError, SpeechProviderError
from app.schemas import (
    FeedbackRequest, FeedbackResponse, Message, StartResponse, TurnResponse, Usage,
)
from app.services import feedback, gnani, margaret

log = logging.getLogger("margaret")

router = APIRouter(prefix="/api", tags=["margaret"])

MAX_AUDIO_BYTES = 3 * 1024 * 1024  # about 90 seconds of 16 kHz mono WAV


def _speak(text: str) -> tuple[str | None, int]:
    """Returns (audio, characters billed). If the voice fails, the page still shows the text."""
    try:
        wav = gnani.synthesize(text)
    except SpeechProviderError as exc:
        log.warning("Text-to-speech failed: %s", exc.reason)
        return None, 0
    return base64.b64encode(wav).decode("ascii"), len(text)


# Plain `def` on purpose: FastAPI runs these in threads, so slow API calls don't block the server.
@router.post("/start", response_model=StartResponse)
def start_session():
    audio, characters = _speak(margaret.OPENING_LINE)
    return StartResponse(
        margaret_reply=margaret.OPENING_LINE,
        trust=margaret.START_TRUST,
        audio_base64=audio,
        usage=Usage(tts_characters=characters),
    )


@router.post("/turn", response_model=TurnResponse)
def take_turn(
    audio: Annotated[UploadFile, File()],
    history: Annotated[Json[list[Message]], Form()],
    trust: Annotated[int, Form(ge=0, le=10)] = margaret.START_TRUST,
):
    wav = audio.file.read(MAX_AUDIO_BYTES + 1)
    if len(wav) > MAX_AUDIO_BYTES:
        raise AudioTooLargeError()

    transcript, seconds = gnani.transcribe(wav)
    if not transcript:
        return TurnResponse(
            transcript="",
            margaret_reply="",
            student_approach="neutral",
            trust=trust,
            retry=True,
            usage=Usage(stt_seconds=seconds),
        )

    turn = margaret.take_turn([m.model_dump() for m in history], transcript, trust)
    reply_audio, characters = _speak(turn["margaret_reply"])
    return TurnResponse(
        transcript=transcript,
        margaret_reply=turn["margaret_reply"],
        student_approach=turn["student_approach"],
        trust=turn["trust"],
        distress_flag=turn["distress_flag"],
        audio_base64=reply_audio,
        usage=Usage(stt_seconds=seconds, tts_characters=characters, **turn["usage"]),
    )


@router.post("/feedback", response_model=FeedbackResponse)
def session_feedback(body: FeedbackRequest):
    result = feedback.make_feedback([m.model_dump() for m in body.history])
    totals = body.usage.model_copy()
    totals.prompt_tokens += result["usage"]["prompt_tokens"]
    totals.completion_tokens += result["usage"]["completion_tokens"]
    return FeedbackResponse(
        feedback=result["feedback"],
        overall_tip=result["overall_tip"],
        usage=totals,
        cost=feedback.estimate_cost(**totals.model_dump()),
    )