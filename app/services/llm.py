"""One small wrapper around Groq: send a prompt, get JSON and token counts back."""
import json
import os

from dotenv import load_dotenv
from groq import Groq, GroqError

from app.exceptions import LLMProviderError

load_dotenv()

GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


def chat_json(system: str, user: str, max_tokens: int = 1200) -> tuple[dict, dict]:
    """Returns (data, usage). usage = {"prompt_tokens": int, "completion_tokens": int}."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise LLMProviderError("GROQ_API_KEY is missing in .env")

    try:
        client = Groq(api_key=key, timeout=15.0, max_retries=1)
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            temperature=0.5,
            max_completion_tokens=max_tokens,  # includes the model's hidden reasoning
            reasoning_effort="low",
            include_reasoning=False,
            response_format={"type": "json_object"},
        )
    except GroqError as exc:
        raise LLMProviderError(str(exc)) from exc

    try:
        data = json.loads(response.choices[0].message.content or "")
    except json.JSONDecodeError as exc:
        raise LLMProviderError("Model did not return valid JSON") from exc
    if not isinstance(data, dict):
        raise LLMProviderError("Model returned JSON that is not an object")

    usage = {
        "prompt_tokens": response.usage.prompt_tokens,
        "completion_tokens": response.usage.completion_tokens,
    }
    return data, usage