"""Sarvam calls that aren't part of the live conversation: decisions, case writing, translation and spelling."""

import base64
import json
import re
from dataclasses import dataclass
from typing import TypeVar

import httpx
from loguru import logger
from openai import AsyncOpenAI, BadRequestError
from pydantic import BaseModel, ValidationError

import config

Shape = TypeVar("Shape", bound=BaseModel)


@dataclass
class Choice:
    """A question with several possible answers, each with a description."""

    question: str
    options: dict[str, str]


async def decide(state: dict, questions: dict[str, str | Choice], timeout: float = 5) -> dict:
    """Ask Sarvam Prism some questions in one go.

    A plain question gets the probability of yes. A Choice gets a probability for
    each option.

    Prism only returns numbers, so it can compare text with a sealed ending
    without being able to repeat it.
    """
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(
            f"{config.SARVAM_URL}/v2/systemone",
            headers={"api-subscription-key": config.SARVAM_API_KEY},
            json={
                "model": "sarvam-prism",
                "state": state,
                "questions": {
                    name: {"type": "choice", "instructions": q.question, "criteria": q.options}
                    if isinstance(q, Choice)
                    else {"type": "noul", "instructions": q}
                    for name, q in questions.items()
                },
            },
        )
    response.raise_for_status()
    answers = response.json()["answers"]
    return {
        name: answers[name]["probabilities"] if isinstance(q, Choice) else float(answers[name]["noul"])
        for name, q in questions.items()
    }


async def translate(text: str, language: str) -> str:
    """Put English into everyday speech in another language, 1000 characters at a time."""
    parts, part = [], ""
    for sentence in re.split(r"(?<=[.!?]) +", text):
        if part and len(part) + len(sentence) >= 1000:
            parts.append(part)
            part = ""
        part = f"{part} {sentence}".strip()
    parts.append(part)

    translated = []
    async with httpx.AsyncClient(timeout=30) as client:
        for part in parts:
            response = await client.post(
                f"{config.SARVAM_URL}/translate",
                headers={"api-subscription-key": config.SARVAM_API_KEY},
                json={
                    "input": part,
                    "source_language_code": "en-IN",
                    "target_language_code": language,
                    "model": "mayura:v1",
                    "mode": "modern-colloquial",
                },
            )
            response.raise_for_status()
            translated.append(response.json()["translated_text"])
    return " ".join(translated)


async def transliterate(text: str, language: str) -> str:
    """Write English letters in the script of another language."""
    async with httpx.AsyncClient(timeout=5) as client:
        response = await client.post(
            f"{config.SARVAM_URL}/transliterate",
            headers={"api-subscription-key": config.SARVAM_API_KEY},
            json={"input": text, "source_language_code": "en-IN", "target_language_code": language},
        )
    response.raise_for_status()
    return response.json()["transliterated_text"]


async def speak(text: str, language: str, rate: int = config.PHONE_RATE) -> bytes:
    """A finished clip in the host's voice, as a WAV file."""
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{config.SARVAM_URL}/text-to-speech",
            headers={"api-subscription-key": config.SARVAM_API_KEY},
            json={
                "text": text,
                "language_code": language,
                "model": config.TTS_MODEL,
                "speaker": config.TTS_VOICE,
                "speech_sample_rate": rate,
                "output_audio_codec": "wav",
            },
        )
    response.raise_for_status()
    return base64.b64decode(response.json()["audios"][0])


async def write(shape: type[Shape], instructions: str, material: str) -> Shape:
    """Have Sarvam 105B fill in a pydantic model."""
    client = AsyncOpenAI(
        api_key=config.SARVAM_API_KEY,
        base_url=f"{config.SARVAM_URL}/v2",
        default_headers={"api-subscription-key": config.SARVAM_API_KEY},
        timeout=180,
    )
    schema = shape.model_json_schema()
    # Sarvam's docs don't say if this model enforces a schema, so ask in words too.
    request = {
        "model": config.WRITER_MODEL,
        "messages": [
            {
                "role": "system",
                "content": f"{instructions}\n\nReply with only JSON that fits this schema:\n"
                + json.dumps(schema, ensure_ascii=False),
            },
            {"role": "user", "content": material},
        ],
        "max_tokens": 4096,  # the most Sarvam's Starter plan allows
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": shape.__name__, "strict": True, "schema": schema},
        },
    }
    # Thinking counts towards the token limit, so if a try fails, stop thinking.
    for effort in ("low", None, None):
        try:
            reply = await client.chat.completions.create(**request, reasoning_effort=effort)
            text = reply.choices[0].message.content or ""
            return shape.model_validate_json(text[text.find("{") : text.rfind("}") + 1])
        except BadRequestError as error:
            logger.warning(f"Sarvam refused the request, so trying without a schema: {error}")
            request.pop("response_format", None)
        except ValidationError as error:
            logger.warning(f"Sarvam's reply didn't fit: {error.error_count()} problems")
    raise RuntimeError("Sarvam didn't write anything usable")
