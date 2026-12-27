"""A whole call, with stand-ins for Twilio and Sarvam. No keys, no network, no cost.

This checks our wiring. It can't check how the real services behave.
"""

import asyncio
import base64
import json
import math
import re
import shutil
from functools import partial
from pathlib import Path

import pytest
import uvicorn
import websockets
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse
from pipecat.audio import g711
from twilio.request_validator import RequestValidator

import call
import cases
import config
import hosts
import play
import sarvam
import server
import switch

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
    speak_rate = "8000"

    def __init__(self, heard, replies, tts_chunks=10, decisions=()):
        self.decisions, self.judged = decisions if callable(decisions) else list(decisions), []
        self.heard, self.replies, self.tts_chunks = list(heard), list(replies), tts_chunks
        self.stt_query, self.prompts, self.said, self.hangups = {}, [], [], []
        self.voices, self.updates = [], []
        self.app = FastAPI()
        self.app.websocket("/stt")(self.stt)
        self.app.websocket("/tts")(self.tts)
        self.app.post("/v2/systemone")(self.prism)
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
                if message["event"] == "config.update":
                    self.updates.append(message)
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
        language = voice = None
        try:
            while True:
                message = await ws.receive_json()
                if message["type"] == "config":
                    language = message["data"]["target_language_code"]
                    voice = message["data"]["speaker"]
                    assert message["data"]["speech_sample_rate"] == self.speak_rate
                elif message["type"] == "text":
                    self.voices.append(voice)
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

    async def prism(self, request: Request):
        self.judged.append(await request.json())
        if callable(self.decisions):
            return {"answers": self.decisions(self.judged[-1])}
        yes, no = self.decisions.pop(0)
        return {"answers": {"yes": {"type": "noul", "noul": yes}, "no": {"type": "noul", "noul": no}}}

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

    async def press(self, keys):
        for key in keys:
            event = {"event": "dtmf", "streamSid": "MZ1", "dtmf": {"track": "inbound_track", "digit": key}}
            await self.ws.send(json.dumps(event))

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


async def post_voice(port, signature, path="/chat"):
    import aiohttp

    async with aiohttp.ClientSession() as session:
        async with session.post(
            f"http://127.0.0.1:{port}{path}",
            data=FORM,
            headers={"Host": HOST, "X-Twilio-Signature": signature},
        ) as response:
            return response.status, await response.text()


def signed(path="/chat"):
    return RequestValidator(config.TWILIO_AUTH_TOKEN).compute_signature(
        f"https://{HOST}{path}", FORM
    )


@pytest.fixture(autouse=True)
def settings(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "SARVAM_API_KEY", "test")
    monkeypatch.setattr(config, "TWILIO_ACCOUNT_SID", "AC1")
    monkeypatch.setattr(config, "TWILIO_AUTH_TOKEN", "test-token")
    monkeypatch.setattr(call, "CALLS_DIR", tmp_path)
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path / "cases")
    monkeypatch.setattr(switch, "STATE", tmp_path / "switch.json")
    switch.turn(True)


def use_stand_ins(monkeypatch, fake_port):
    def aimed_at(cls, **where):
        return type(cls.__name__, (cls,), {"__init__": lambda self, **kw: cls.__init__(self, **where, **kw)})

    base = f"127.0.0.1:{fake_port}"
    monkeypatch.setattr(config, "SARVAM_URL", f"http://{base}")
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


async def with_call(monkeypatch, services, conversation, path="/chat"):
    fake, fake_task, fake_port = await serve(services.app)
    ours, our_task, port = await serve(server.app)
    use_stand_ins(monkeypatch, fake_port)

    try:
        status, twiml = await post_voice(port, signed(path), path)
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
    assert services.prompts[0][0]["content"] == hosts.CHAT
    assert services.prompts[0][-1]["content"].startswith("My day was good.\n\n[Reply in English")
    assert "[Reply in Tamil" in services.prompts[1][-1]["content"]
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
    assert services.prompts[1][-1]["content"].startswith("Wait, stop.")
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
    token = server.issue_pass("CA9", hosts.chat())
    assert not server.use_pass("CA8", token)
    assert server.use_pass("CA9", token)
    assert not server.use_pass("CA9", token)


YES, NO, UNCLEAR = (0.95, 0.02), (0.03, 0.96), (0.5, 0.4)


async def answer(caller, services, times=1):
    """Hear the opening, then answer the permission question."""
    await until(lambda: caller.audio >= 10, "the opening")
    await asyncio.sleep(1.5)
    for turn in range(1, times + 1):
        await caller.say_something()
        await until(lambda: len(services.judged) == turn, "the answer to be judged")
        await asyncio.sleep(1.5)


def test_a_story_is_saved_only_after_a_yes(monkeypatch, tmp_path):
    made = []

    async def make(path):
        made.append(path)
        raise ValueError("not in this test")

    monkeypatch.setattr(cases, "make", make)
    services = FakeServices(
        heard=[("Hmm?", "en-IN"), ("Yes.", "en-IN")],
        replies=["Did something ever go missing?"],
        decisions=[UNCLEAR, YES],
    )
    held = []

    async def conversation(caller):
        await answer(caller, services)
        held.append(list(tmp_path.glob("*.jsonl")))
        await caller.say_something()
        await until(lambda: services.prompts, "the interview to begin")
        await asyncio.sleep(1.5)

    asyncio.run(with_call(monkeypatch, services, conversation, "/story?language=en-IN"))
    assert held == [[]]
    assert services.judged[1]["state"]["answer"] == "Yes."
    assert services.stt_query["silence_duration_ms"] == "1800"
    assert [line["who"] for line in record(tmp_path) if "who" in line][:2] == ["ai", "caller"]
    assert len(made) == 1


@pytest.mark.parametrize("decisions", [[NO], [UNCLEAR] * 3])
def test_without_a_yes_nothing_is_saved(monkeypatch, tmp_path, decisions):
    services = FakeServices(
        heard=[("Mm.", "en-IN")] * 3, replies=[], decisions=decisions, tts_chunks=5
    )

    async def conversation(caller):
        await answer(caller, services, len(decisions) - 1)
        before = caller.audio
        await caller.say_something()
        await until(lambda: services.hangups, "the hang-up")
        assert caller.audio >= before + 12  # half a second, the whole goodbye

    asyncio.run(with_call(monkeypatch, services, conversation, "/story?language=ta-IN"))
    assert "பதிவு பண்ணல" in services.said[-1][1]
    assert not services.prompts
    assert not list(tmp_path.glob("*.jsonl"))


def draft_case(**changes):
    case = {
        "code": "1210",
        "status": "draft",
        "problem": None,
        "language": "en-IN",
        "read_back": "It is called The Missing Tiffin.",
        "title": "The Missing Tiffin",
        **changes,
    }
    (cases.CASES_DIR / "1210").mkdir(parents=True)
    cases.save("1210", case)


@pytest.mark.parametrize("decision, status", [(YES, "approved"), (NO, "draft")])
def test_only_a_yes_opens_a_case(monkeypatch, decision, status):
    draft_case()
    services = FakeServices(heard=[("Well.", "en-IN")], replies=[], decisions=[decision])

    async def conversation(caller):
        await answer(caller, services)
        await until(lambda: services.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, services, conversation, "/approve?code=1210"))
    assert "The Missing Tiffin" in " ".join(text for _, text in services.said)
    assert cases.load("1210")["status"] == status


def test_no_answer_from_prism_is_not_a_yes(monkeypatch):
    draft_case()
    services = FakeServices(heard=[("Yes.", "en-IN")] * 3, replies=[])

    async def broken(*_):
        services.judged.append(None)
        raise TimeoutError

    monkeypatch.setattr(sarvam, "decide", broken)

    async def conversation(caller):
        await answer(caller, services, 3)
        await until(lambda: services.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, services, conversation, "/approve?code=1210"))
    assert cases.load("1210")["status"] == "draft"


def test_a_leaky_case_cannot_be_read_out():
    draft_case(problem="The case gives away the secret detail.")
    with pytest.raises(KeyError):
        hosts.approval("1210")


def test_playing_a_case(monkeypatch):
    """A question opens a clue in the character's own voice, and a spoiler is swapped out."""
    shutil.copytree(Path(play.__file__).parent / "example", cases.CASES_DIR / "1210")
    names = ["Murugan", "Meenakshi", "Selvam"]
    stage = {"voices": dict(zip(names, ["v1", "v2", "v3"])), "scenes": {"en-IN": "A mystery."}, "spellings": {}}
    cases.write_json(cases.CASES_DIR / "1210" / "stage.json", stage)

    def judge(body):
        state, answers = body["state"], {}
        for name, question in body["questions"].items():
            if question["type"] == "choice":
                answers[name] = {"probabilities": {o: float(o == "Murugan") for o in question["criteria"]}}
            else:
                yes = "college" in state.get("line", "") or (name == "clue_0" and "lunch" in state["said"])
                answers[name] = {"noul": float(yes)}
        return answers

    services = FakeServices(
        heard=[("Murugan, did you give him the lunch?", "en-IN"), ("Where was he then?", "en-IN")],
        replies=["He went to the college."],
        decisions=judge,
    )

    async def conversation(caller):
        await until(lambda: caller.audio >= 10, "the opening")
        await asyncio.sleep(1.5)
        for turn in (1, 2):
            await caller.say_something()
            await until(lambda: len(services.said) >= turn * 2, "a reply")
            await asyncio.sleep(1.5)

    asyncio.run(with_call(monkeypatch, services, conversation, "/play?code=1210"))
    assert json.loads(services.stt_query["keyterms"]) == names
    assert len(services.prompts) == 1  # a clue is already written, so the AI is asked only for the second reply
    assert services.voices[0] == config.TTS_VOICE and set(services.voices[1:]) == {"v1"}
    spoken = " ".join(text for _, text in services.said)
    assert "Another man was on duty" in spoken and "Only Grandma does" in spoken and "college" not in spoken


def add_example():
    shutil.copytree(Path(play.__file__).parent / "example", cases.CASES_DIR / "1210")
    stage = {"voices": {"Murugan": "v1", "Meenakshi": "v2", "Selvam": "v3"}, "scenes": {"en-IN": "The curtain rises."}, "spellings": {}}
    cases.write_json(cases.CASES_DIR / "1210" / "stage.json", stage)


def nobody_new(body):
    return {
        name: {"probabilities": {o: float(o == "Murugan") for o in q["criteria"]}}
        if q["type"] == "choice"
        else {"noul": 0.0}
        for name, q in body["questions"].items()
    }


@pytest.mark.parametrize("keyed", [True, False])
def test_ringing_in_with_a_code(monkeypatch, keyed):
    add_example()
    question = ("Murugan, hello there.", "en-IN")
    services = FakeServices(
        heard=[question] if keyed else [("My code is twelve", "en-IN"), ("one zero.", "en-IN"), question],
        replies=["Hello to you."],
        decisions=nobody_new,
        tts_chunks=5,
    )

    async def conversation(caller):
        await until(lambda: caller.audio >= 10, "the greeting")
        await asyncio.sleep(1)
        if keyed:
            await caller.press("1210")
        else:
            await caller.say_something()
            await until(lambda: "Go on." in services.said[-1][1], "a nudge")
            await asyncio.sleep(1)
            await caller.say_something()
        await until(lambda: "Tiffin" in services.said[-1][1], "the scene")
        await asyncio.sleep(1.5)
        await caller.say_something()
        await until(lambda: services.voices[-1] == "v1", "a character to answer")

    asyncio.run(with_call(monkeypatch, services, conversation, "/voice"))
    assert "I'm an AI" in services.said[0][1]
    assert "Selvam" in str(services.updates[0]["keyterms"])
    assert len(services.prompts) == 1


def test_three_wrong_codes_end_the_call(monkeypatch):
    draft_case()  # not approved, so it must look the same as a code that doesn't exist
    services = FakeServices(heard=[("1210", "en-IN"), ("Um.", "en-IN")], replies=[], tts_chunks=5)

    async def conversation(caller):
        await until(lambda: caller.audio >= 10, "the greeting")
        await asyncio.sleep(1)
        await caller.press("9999")
        await until(lambda: "can't find a mystery" in services.said[-1][1], "a no")
        await asyncio.sleep(1)
        for _ in range(2):
            heard = len(services.said)
            await caller.say_something()
            await until(lambda: len(services.said) > heard, "an answer")
            await asyncio.sleep(1)
        await until(lambda: services.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, services, conversation, "/voice"))
    assert "Goodbye" in " ".join(text for _, text in services.said)
    assert not services.prompts


def test_a_murmur_gets_no_answer(monkeypatch):
    add_example()
    fake = FakeServices(
        heard=[("Uh.", "en-IN"), ("Murugan, were you scared?", "en-IN")],
        replies=["Me? Never."],
        decisions=lambda body: nobody_new(body),
    )

    async def conversation(caller):
        await until(lambda: caller.audio >= 10, "the opening")
        await asyncio.sleep(1.5)
        await caller.say_something()
        await asyncio.sleep(2)
        assert len(fake.said) == 1
        await caller.say_something()
        await until(lambda: any("Never" in text for _, text in fake.said), "the reply")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))
    assert len(fake.prompts) == 1 and "Uh" not in str(fake.prompts[0])
