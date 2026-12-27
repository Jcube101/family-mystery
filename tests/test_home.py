"""The call home, with stand-ins for Twilio and Sarvam."""

import asyncio
from types import SimpleNamespace

import pytest
from test_browser import web  # noqa: F401  (a fixture)
from test_call import FORM, HOST, NO, YES, FakeServices, answer, draft_case, post_voice, serve, signed, until, with_call
from test_call import settings  # noqa: F401  (a fixture)
from test_ending import finds_everything, one_holder, said, win  # noqa: F401  (one_holder is a fixture)

import cases
import config
import ending
import home
import hosts
import sarvam
import server
import switch

PHONE = "+15550100009"


@pytest.fixture
def twilio(monkeypatch, tmp_path):
    """Collects the new instructions given to live calls."""
    changed = []

    class Client:
        def __init__(self, *_):
            pass

        def calls(self, sid):
            return SimpleNamespace(update=lambda twiml: changed.append((sid, twiml)))

    async def speak(text, language):
        return b"RIFF" + text.encode()

    monkeypatch.setattr(home, "Client", Client)
    monkeypatch.setattr(home, "SAID_DIR", tmp_path / "said")
    monkeypatch.setattr(sarvam, "speak", speak)
    monkeypatch.setattr(config, "TWILIO_NUMBER", "+15550100000")
    return changed


def judged(answers):
    """Prism, for a player who finds everything and then answers the offer."""

    def decide(request):
        if set(request["questions"]) == {"yes", "no"}:
            yes, no = answers
            return {"yes": {"type": "noul", "noul": yes}, "no": {"type": "noul", "noul": no}}
        return finds_everything(request)

    return decide


async def guess_then_answer(caller, fake):
    await win(caller, fake)
    await asyncio.sleep(2)
    await caller.say_something()
    await until(lambda: said(fake, "Shall I ring Grandma"), "the offer")
    await asyncio.sleep(2)
    await caller.say_something()


def solved(decision):
    heard = [("Murugan, tell me.", "en-IN"), ("He went to town?", "en-IN"), ("Well.", "en-IN")]
    return FakeServices(heard=heard, replies=["I will tell you all."], decisions=judged(decision))


@pytest.fixture
def real_case(one_holder):  # noqa: F811
    (cases.CASES_DIR / "1210" / "ending.json").unlink()
    cases.save_storyteller_phone("1210", PHONE)


def test_a_yes_connects_the_player_to_the_storyteller(monkeypatch, real_case, twilio):
    fake = solved(YES)

    async def conversation(caller):
        await guess_then_answer(caller, fake)
        await until(lambda: twilio, "the call home")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))
    [(sid, twiml)] = twilio
    assert sid == FORM["CallSid"] and PHONE in twiml and f"https://{HOST}/play?step=answered" in twiml
    assert said(fake, "won't listen in or record")
    assert not fake.hangups  # hanging up now would cut off the player


def test_without_a_yes_nobody_is_rung(monkeypatch, real_case, twilio):
    fake = solved(NO)

    async def conversation(caller):
        await guess_then_answer(caller, fake)
        await until(lambda: said(fake, "ring Grandma now"), "the send-off")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))
    assert not twilio


def test_if_the_call_home_fails_the_player_is_told(monkeypatch, real_case, twilio):
    fake = solved(YES)

    async def broken(*_):
        raise TimeoutError

    monkeypatch.setattr(home, "connect", broken)

    async def conversation(caller):
        await guess_then_answer(caller, fake)
        await until(lambda: said(fake, "ring Grandma now"), "the send-off")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))


def test_a_storyteller_who_has_not_agreed_is_never_offered(monkeypatch, one_holder, twilio):  # noqa: F811
    (cases.CASES_DIR / "1210" / "ending.json").unlink()
    monkeypatch.setattr(ending, "GUESS_SECONDS", 0.5)
    fake = solved(YES)

    async def conversation(caller):
        await win(caller, fake)
        await until(lambda: said(fake, "ring Grandma now"), "the send-off")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))
    assert not said(fake, "Shall I ring") and not twilio


@pytest.mark.parametrize(("second", "phone"), [(YES, FORM["To"]), (NO, None)])
def test_the_storyteller_decides_if_they_may_be_rung(monkeypatch, second, phone):
    draft_case()
    monkeypatch.setitem(FORM, "Direction", "outbound-api")
    fake = FakeServices(heard=[("Well.", "en-IN")] * 2, replies=[], decisions=[YES, second])

    async def conversation(caller):
        await answer(caller, fake)
        await until(lambda: said(fake, "may I ring you"), "the second question")
        await asyncio.sleep(2)
        await caller.say_something()
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/approve?code=1210"))
    assert cases.load("1210")["status"] == "approved"
    assert cases.storyteller_phone("1210") == phone


async def steps(path):
    ours, task, port = await serve(server.app)
    try:
        assert (await post_voice(port, "wrong", path))[0] == 403
        return await post_voice(port, signed(path), path)
    finally:
        ours.should_exit = True
        await task


@pytest.mark.parametrize("bridged", ["true", "false"])
def test_after_the_call_home(monkeypatch, bridged):
    monkeypatch.setitem(FORM, "DialBridged", bridged)
    status, twiml = asyncio.run(steps("/play?step=after&language=ta-IN"))
    assert status == 200 and "<Hangup" in twiml
    assert ("ta-IN/home_missed.wav" in twiml) == (bridged == "false")


def test_the_storyteller_must_press_a_key():
    status, twiml = asyncio.run(steps("/play?step=answered&language=en-IN"))
    assert status == 200 and "<Gather" in twiml and "home_hello.wav" in twiml and twiml.index("<Hangup") > twiml.index("</Gather>")
    assert "<Hangup" not in asyncio.run(steps("/play?step=join&language=en-IN"))[1]
    assert asyncio.run(steps("/play?step=other&language=en-IN"))[0] == 404


def test_closed_lines_ring_nobody():
    switch.turn(False)
    assert "Gather" not in asyncio.run(steps("/play?step=answered&language=en-IN"))[1]


def test_the_fixed_words_are_made_once(web, twilio, monkeypatch):  # noqa: F811
    first = web.get("/web/said/ta-IN/home_hello.wav")
    assert first.status_code == 200 and hosts.LINES["ta-IN"]["home_hello"].encode() in first.content

    async def broken(*_):
        raise TimeoutError

    monkeypatch.setattr(sarvam, "speak", broken)
    assert web.get("/web/said/ta-IN/home_hello.wav").content == first.content
    assert web.get("/web/said/hi-IN/home_hello.wav").status_code == 503
    assert web.get("/web/said/en-IN/story.wav").status_code == 404
