"""The shapes of data going in and out of the API."""
from typing import Literal

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: Literal["student", "margaret"]
    text: str = Field(max_length=1000)


class Usage(BaseModel):
    stt_seconds: float = Field(default=0, ge=0)
    tts_characters: int = Field(default=0, ge=0)
    prompt_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)


class StartResponse(BaseModel):
    margaret_reply: str
    trust: int
    audio_base64: str | None = None
    usage: Usage


class TurnResponse(BaseModel):
    transcript: str
    margaret_reply: str
    student_approach: str
    trust: int
    distress_flag: bool = False
    retry: bool = False  # True = nothing was heard, ask the student to speak again
    audio_base64: str | None = None
    usage: Usage


class FeedbackRequest(BaseModel):
    history: list[Message] = Field(max_length=100)
    usage: Usage  # running total for the whole session, kept by the browser


class AreaFeedback(BaseModel):
    comment: str
    quote: str
    quote_matched: bool


class CostEstimate(BaseModel):
    stt_inr: float
    tts_inr: float
    llm_inr: float
    total_inr: float
    note: str


class FeedbackResponse(BaseModel):
    feedback: dict[str, AreaFeedback]
    overall_tip: str
    usage: Usage
    cost: CostEstimate