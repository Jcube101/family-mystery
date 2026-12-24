"""A whole call, with stand-ins for Twilio and Sarvam. No keys, no network, no cost.

This checks our wiring. It can't check how the real services behave.
"""

import asyncio
import base64
import json
import math
import re
from functools import partial

import pytest
import uvicorn
import websockets
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pipecat.audio import g711
from twilio.request_validator import RequestValidator

import call
import config
import server

HOST = "example.ngrok-free.app"
FORM = {"CallSid": "CA123", "From": "+15550100001", "To": "+15550100000"}
CHUNK = 160  # 20 ms at 8 kHz

SPEECH = g711.pcm_to_ulaw(
    b"".join(
        int(12000 * math.sin(i / 4)).to_bytes(2, "little", signed=True) for i in range(CHUNK)
    )
)
SILENCE = g711.pcm_to_ulaw(b"\0\0" * CHUNK)


class FakeServices:
    """Speaks just enough of Sarvam's and Twilio's protocols."""

    pause_bytes = 1600  # 100 ms, to keep the tests quick

    def __init__(self, heard, replies, tts_chunks=10):
        self.heard, self.replies, self.tts_chunks = list(heard), list(replies), tts_chunks
        self.stt_query, self.prompts, self.said, self.hangups = {}, [], [], []
        self.app = FastAPI()
        self.app.websocket("/stt")(self.stt)
        self.app.websocket("/tts")(self.tts)
        self.app.post("/llm/chat/completions")(self.llm)
        self.app.post("/2010-04-01/Accounts/{account}/Calls/{sid}")(self.hangup)

    async def stt(self, ws: WebSocket):
        await ws.accept()
        self.stt_query = dict(ws.query_params)
        await ws.send_json({"event": "session.begin", "request_id": "r1"})
        speaking, quiet = False, 0
        try:
            while True:
                message = await ws.receive_json()
                if message["event"] == "end":
                    await ws.send_json({"event": "session.end"})
                if message["event"] != "audio_input":
                    continue
                pcm = base64.b64decode(message["audio"])
                loud = max(abs(s) for s in memoryview(pcm).cast("h")) > 1000
                if loud and not speaking:
                    speaking = True
                    await ws.send_json({"event": "vad.speech_start"})
                quiet = 0 if loud else quiet + len(pcm)
                if speaking and quiet >= self.pause_bytes:
                    speaking = False
                    text, language = self.heard.pop(0)
                    await ws.send_json({"event": "vad.speech_end"})
                    await ws.send_json(
                        {
                            "event": "transcript.final",
                            "text": text,
                            "language": language,
                            "language_confidence": 0.9,
                        }
                    )
        except WebSocketDisconnect:
            pass

    async def tts(self, ws: WebSocket):
        await ws.accept()
        language = None
        try:
            while True:
                message = await ws.receive_json()
                if message["type"] == "config":
                    language = message["data"]["target_language_code"]
                    assert message["data"]["speech_sample_rate"] == "8000"
                elif message["type"] == "text":
                    self.said.append((language, message["data"]["text"].strip()))
                elif message["type"] == "flush":
                    audio = base64.b64encode(b"\x00\x10" * 800).decode()  # 100 ms
                    for _ in range(self.tts_chunks):
                        await ws.send_json({"type": "audio", "data": {"audio": audio}})
                    await ws.send_json({"type": "event", "data": {"event_type": "final"}})
        except WebSocketDisconnect:
            pass

    async def llm(self, request: Request):
        self.prompts.append((await request.json())["messages"])
        reply = self.replies.pop(0)

        async def stream():
            for word in re.findall(r"\S+\s*", reply):
                chunk = {
                    "id": "1",
                    "object": "chat.completion.chunk",
                    "created": 0,
                    "model": "fake",
                    "choices": [{"index": 0, "delta": {"content": word}, "finish_reason": None}],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(stream(), media_type="text/event-stream")

    async def hangup(self, sid: str):
        self.hangups.append(sid)
        return {}


class Caller:
    """The phone's end of a Twilio Media Stream."""

    def __init__(self, ws):
        self.ws, self.audio, self.cleared, self.talking = ws, 0, 0, False

    async def start(self, token):
        await self.ws.send(json.dumps({"event": "connected", "protocol": "Call"}))
        start = {
            "streamSid": "MZ1",
            "callSid": "CA123",
            "accountSid": "AC1",
            "customParameters": {"pass": token},
        }
        await self.ws.send(json.dumps({"event": "start", "streamSid": "MZ1", "start": start}))

    async def microphone(self):
        while True:
            payload = base64.b64encode(SPEECH if self.talking else SILENCE).decode()
            await self.ws.send(
                json.dumps({"event": "media", "streamSid": "MZ1", "media": {"payload": payload}})
            )
            await asyncio.sleep(0.02)

    async def ear(self):
        async for raw in self.ws:
            event = json.loads(raw)["event"]
            self.audio += event == "media"
            self.cleared += event == "clear"

    async def say_something(self):
        self.talking = True
        await asyncio.sleep(0.4)
        self.talking = False


async def until(condition, what, seconds=10):
    for _ in range(int(seconds / 0.02)):
        if condition():
            return
        await asyncio.sleep(0.02)
    raise AssertionError(f"Timed out waiting for {what}")


async def serve(app):
    web = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning"))
    task = asyncio.create_task(web.serve())
    await until(lambda: web.started, "a test server")
    return web, task, web.servers[0].sockets[0].getsockname()[1]


async def post_voice(port, signature):
    import aiohttp

    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"http://127.0.0.1:{port}/voice",
            data=FORM,
            headers={"Host": HOST, "X-Twilio-Signature": signature},
        ) as response:
            return response.status, await response.text()


def signed():
    return RequestValidator(config.TWILIO_AUTH_TOKEN).compute_signature(
        f"https://{HOST}/voice", FORM
    )


@pytest.fixture(autouse=True)
def settings(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SARVAM_API_KEY", "test")
    monkeypatch.setattr(config, "TWILIO_ACCOUNT_SID", "AC1")
    monkeypatch.setattr(config, "TWILIO_AUTH_TOKEN", "test-token")
    monkeypatch.setattr(call, "CALLS_DIR", tmp_path)


async def with_call(monkeypatch, services, conversation):
    fake, fake_task, fake_port = await serve(services.app)
    ours, our_task, port = await serve(server.app)

    def aimed_at(cls, **where):
        return type(cls.__name__, (cls,), {"__init__": lambda self, **kw: cls.__init__(self, **where, **kw)})

    base = f"127.0.0.1:{fake_port}"
    monkeypatch.setattr(
        call, "SarvamRealtimeSTTService", aimed_at(call.SarvamRealtimeSTTService, base_url=f"ws://{base}/stt")
    )
    monkeypatch.setattr(
        call, "SarvamLLMService", aimed_at(call.SarvamLLMService, base_url=f"http://{base}/llm")
    )
    monkeypatch.setattr(call, "Voice", aimed_at(call.Voice, url=f"ws://{base}/tts"))
    monkeypatch.setattr(
        call, "TwilioFrameSerializer", partial(call.TwilioFrameSerializer, base_url=f"http://{base}")
    )

    try:
        status, twiml = await post_voice(port, signed())
        assert status == 200
        assert f'<Stream url="wss://{HOST}/ws">' in twiml
        token = re.search(r'name="pass" value="([^"]+)"', twiml)[1]
        async with websockets.connect(f"ws://127.0.0.1:{port}/ws") as ws:
            caller = Caller(ws)
            await caller.start(token)
            ear = asyncio.create_task(caller.ear())
            microphone = asyncio.create_task(caller.microphone())
            try:
                await conversation(caller)
            finally:
                microphone.cancel()
                ear.cancel()
    finally:
        fake.should_exit = ours.should_exit = True
        await asyncio.gather(fake_task, our_task)


def record(tmp_path):
    [path] = tmp_path.glob("*.jsonl")
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]


def test_speak_and_be_answered(monkeypatch, tmp_path):
    services = FakeServices(
        heard=[("My day was good.", "en-IN"), ("நான் tiffin சாப்பிட்டேன்.", "ta-IN")],
        replies=["Lovely. What happened?", "ஆஹா! என்ன tiffin?"],
    )

    async def conversation(caller):
        await until(lambda: caller.audio >= 10, "the greeting")
        await asyncio.sleep(1.5)
        for turn in (1, 2):
            before = caller.audio
            await caller.say_something()
            await until(lambda: len(services.prompts) == turn, "the caller's words to arrive")
            await until(lambda: caller.audio >= before + 10, "a spoken reply")
            await asyncio.sleep(1.5)

    asyncio.run(with_call(monkeypatch, services, conversation))

    assert services.stt_query["language_code"] == "auto"
    assert services.stt_query["mode"] == "codemix"
    assert services.stt_query["sample_rate"] == "8000"
    assert "I'm an AI" in services.said[0][1]
    assert services.prompts[0][-1] == {"role": "user", "content": "My day was good."}
    assert {language for language, text in services.said if "tiffin" in text} == {"ta-IN"}
    assert {language for language, text in services.said if "happened" in text} == {"en-IN"}

    lines = record(tmp_path)
    heard = [line for line in lines if "heard" in line]
    assert [(h["language"], h["language_confidence"]) for h in heard] == [("en-IN", 0.9), ("ta-IN", 0.9)]
    assert [line["who"] for line in lines if "who" in line] == ["ai", "caller", "ai", "caller", "ai"]


def test_talking_over_the_ai_stops_it(monkeypatch, tmp_path):
    services = FakeServices(
        heard=[("Tell me a long story.", "en-IN"), ("Wait, stop.", "en-IN")],
        replies=["Once upon a time.", "Okay."],
        tts_chunks=30,  # three seconds of speech
    )

    async def conversation(caller):
        await until(lambda: caller.audio >= 10, "the greeting")
        await asyncio.sleep(4)
        before = caller.audio
        await caller.say_something()
        await until(lambda: caller.audio >= before + 10, "the story to start")
        cleared = caller.cleared
        await caller.say_something()
        await until(lambda: caller.cleared > cleared, "the story to be cut off")
        await until(lambda: len(services.prompts) == 2, "the interruption to be answered")
        await asyncio.sleep(0.5)

    asyncio.run(with_call(monkeypatch, services, conversation))
    assert services.prompts[1][-1]["content"] == "Wait, stop."
    assert any(line.get("interrupted") for line in record(tmp_path))


def test_we_hang_up_at_the_time_limit(monkeypatch):
    monkeypatch.setattr(config, "MAX_CALL_MINUTES", 0.05)
    services = FakeServices(heard=[], replies=[])

    async def conversation(caller):
        await until(lambda: services.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, services, conversation))
    assert services.hangups == ["CA123.json"]


def test_strangers_are_refused():
    async def check():
        web, task, port = await serve(server.app)
        try:
            assert (await post_voice(port, "wrong"))[0] == 403
            async with websockets.connect(f"ws://127.0.0.1:{port}/ws") as ws:
                await Caller(ws).start("guess")
                with pytest.raises(websockets.ConnectionClosed) as closed:
                    await ws.recv()
                assert closed.value.rcvd.code == 1008
        finally:
            web.should_exit = True
            await task

    asyncio.run(check())


def test_a_pass_works_once():
    token = server.issue_pass("CA9")
    assert not server.use_pass("CA8", token)
    assert server.use_pass("CA9", token)
    assert not server.use_pass("CA9", token)
