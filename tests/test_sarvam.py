"""What we send Sarvam, and how we cope with what comes back."""

import asyncio
import json
from functools import partialmethod

import httpx
import httpx2  # the OpenAI library uses this one
import pytest
from pydantic import BaseModel

import sarvam


class Pet(BaseModel):
    name: str


def answer_with(monkeypatch, *replies):
    """Replace the network. Each reply is (status, body)."""
    sent, waiting = [], list(replies)

    async def send(_client, library, request, **_):
        sent.append((request.url.path, json.loads(request.content)))
        status, body = waiting.pop(0)
        return library.Response(status, json=body, request=request)

    monkeypatch.setattr(sarvam.config, "SARVAM_API_KEY", "test")
    monkeypatch.setattr(httpx.AsyncClient, "send", partialmethod(send, httpx))
    monkeypatch.setattr(httpx2.AsyncClient, "send", partialmethod(send, httpx2))
    return sent


def said(text):
    choice = {"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}
    return 200, {"id": "1", "object": "chat.completion", "created": 0, "model": "m", "choices": [choice]}


def test_decide(monkeypatch):
    sent = answer_with(monkeypatch, (200, {"answers": {"yes": {"type": "noul", "noul": 0.9}}}))
    assert asyncio.run(sarvam.decide({"a": "b"}, {"yes": "Is it?"})) == {"yes": 0.9}
    path, body = sent[0]
    assert path == "/v2/systemone"
    assert body["questions"] == {"yes": {"type": "noul", "instructions": "Is it?"}}


def test_write_reads_json_inside_a_fence(monkeypatch):
    sent = answer_with(monkeypatch, said('```json\n{"name": "Mani"}\n```'))
    assert asyncio.run(sarvam.write(Pet, "Name it", "A cat")).name == "Mani"
    assert sent[0][0] == "/v2/chat/completions"


def test_write_tries_again_without_thinking(monkeypatch):
    sent = answer_with(monkeypatch, said('{"na'), said('{"name": "Mani"}'))
    assert asyncio.run(sarvam.write(Pet, "Name it", "A cat")).name == "Mani"
    assert [body["reasoning_effort"] for _, body in sent] == ["low", None]


def test_write_copes_if_schemas_are_refused(monkeypatch):
    sent = answer_with(monkeypatch, (400, {"error": {"message": "no"}}), said('{"name": "Mani"}'))
    assert asyncio.run(sarvam.write(Pet, "Name it", "A cat")).name == "Mani"
    assert "response_format" not in sent[1][1]


def test_write_gives_up(monkeypatch):
    answer_with(monkeypatch, *[said("Sorry")] * 3)
    with pytest.raises(RuntimeError):
        asyncio.run(sarvam.write(Pet, "Name it", "A cat"))


def test_transliterate(monkeypatch):
    sent = answer_with(monkeypatch, (200, {"transliterated_text": "செல்வம்"}))
    assert asyncio.run(sarvam.transliterate("selvam", "ta-IN")) == "செல்வம்"
    assert sent[0][0] == "/transliterate" and sent[0][1]["target_language_code"] == "ta-IN"


def test_translate_splits_long_text(monkeypatch):
    sent = answer_with(monkeypatch, *[(200, {"translated_text": "க."})] * 2)
    assert asyncio.run(sarvam.translate("Word word word. " * 100, "ta-IN")) == "க. க."
    assert all(path == "/translate" and len(body["input"]) <= 1000 for path, body in sent)
