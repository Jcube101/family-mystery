"""Deciding whether somebody clearly said yes. Sarvam Prism scores the answer, and anything but a clear yes isn't one."""

from loguru import logger

import sarvam

# How sure Prism must be that the caller said yes, or no, before we act on it.
SURE = 0.8

PERMISSION_QUESTIONS = {
    "yes": "Does the `answer` clearly say yes to the `question`?",
    "no": "Does the `answer` say no to the `question`?",
}


def judge(odds: dict[str, float]) -> str:
    if odds["yes"] >= SURE and odds["no"] < 0.5:
        return "yes"
    if odds["no"] >= SURE and odds["yes"] < 0.5:
        return "no"
    return "unclear"


async def verdict(question: str, answer: str) -> str:
    """yes, no or unclear. It is unclear if Prism is slow or unavailable."""
    try:
        odds = await sarvam.decide({"question": question, "answer": answer}, PERMISSION_QUESTIONS)
    except Exception as error:
        logger.warning(f"Couldn't judge the answer, so it isn't a yes: {error!r}")
        return "unclear"
    logger.info(f"Permission: {judge(odds)} {odds}")
    return judge(odds)


def latest_words(messages: list[dict]) -> str:
    """Everything said since we last spoke, as a pause can split one answer in two."""
    said = []
    for message in reversed(messages):
        if message["role"] != "user":
            break
        said.insert(0, message["content"])
    return " ".join(said)
