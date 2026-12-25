"""Sarvam calls that aren't part of the live conversation: decisions and case writing."""

import json
from typing import TypeVar

import httpx
from loguru import logger
from openai import AsyncOpenAI, BadRequestError
from pydantic import BaseModel, ValidationError

import config

Shape = TypeVar("Shape", bound=BaseModel)


async def decide(state: dict, questions: dict[str, str], timeout: float = 5) -> dict[str, float]:
    """Ask Sarvam Prism yes/no questions. Returns the probability of yes for each.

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
                    name: {"type": "noul", "instructions": text} for name, text in questions.items()
                },
            },
        )
    response.raise_for_status()
    answers = response.json()["answers"]
    return {name: float(answers[name]["noul"]) for name in questions}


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
