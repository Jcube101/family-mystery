"""How a game finishes, with stand-ins for Twilio and Sarvam."""

import asyncio
import json
import wave

import pytest
from test_browser import browser_services, with_browser_call
from test_call import FakeServices, add_example, until, with_call
from test_call import settings  # noqa: F401  (a fixture)
from test_play import ask, game, prism

import call
import cases
import config
import ending
import hosts
import play
from lines import line

CASE = json.loads((cases.Path(play.__file__).parent / "example/case.json").read_text(encoding="utf-8"))
HEART = json.loads((cases.Path(play.__file__).parent / "example/ending.json").read_text(encoding="utf-8"))


def finds_everything(request):
    """Prism, for a player whose question opens whatever is left."""
    answers = {}
    for name, question in request["questions"].items():
        if question["type"] == "choice":
            answers[name] = {"probabilities": {o: float(o == "Murugan") for o in question["criteria"]}}
        else:
            answers[name] = {"noul": 0.9 if name.startswith("clue_") else 0.0}
    return {name: {"type": "x", **answer} for name, answer in answers.items()}


@pytest.fixture
def one_holder(monkeypatch):
    """Murugan has the only clue, so that one question can win the game."""
    add_example()
    case = cases.load("1210")
    cases.save("1210", {**case, "clues": case["clues"][:1]})


@pytest.fixture
def example():
    add_example()


def services(**changes):
    made = FakeServices(heard=[("Murugan, tell me.", "en-IN"), ("He went to town?", "en-IN")],
                        replies=["I will tell you all."], decisions=finds_everything, **changes)
    return made


async def win(caller, fake, words="Another man was on duty"):
    await until(lambda: caller.audio >= 10, "the opening")
    await asyncio.sleep(1.5)
    await caller.say_something()
    await until(lambda: said(fake, words), "the last clue")
    await until(lambda: said(fake, "found every clue"), "the host's finish")


def said(fake, words):
    return any(words in text for _, text in fake.said)


def test_a_guess_puts_you_through_to_the_stand_in(monkeypatch, one_holder, tmp_path):
    fake = services()

    async def conversation(caller):
        await win(caller, fake)
        await asyncio.sleep(2)
        await caller.say_something()
        await until(lambda: said(fake, "putting you through"), "the hand-over")
        await until(lambda: said(fake, HEART["en-IN"][:40]), "the ending")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))
    voices = dict(zip((text for _, text in fake.said), fake.voices))
    assert voices[HEART["en-IN"]] == config.STORYTELLER_VOICE
    assert next(v for text, v in voices.items() if "whole story" in text) == config.TTS_VOICE
    assert not fake.prompts  # the clue was already written, and the guess never reaches the AI


def test_a_guess_can_have_a_pause_in_it(monkeypatch, one_holder):
    fake = services()
    fake.heard.append(("And he sold his watch.", "en-IN"))
    monkeypatch.setattr(ending, "GUESS_PAUSE", 2)

    async def conversation(caller):
        await win(caller, fake)
        await asyncio.sleep(2)
        await caller.say_something()
        await asyncio.sleep(1.5)
        assert not said(fake, "putting you through")
        await caller.say_something()
        await asyncio.sleep(1.5)
        assert not said(fake, "putting you through")
        await until(lambda: said(fake, "putting you through"), "the hand-over")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))


def test_a_silent_player_is_put_through_anyway(monkeypatch, one_holder):
    fake = services()
    monkeypatch.setattr(ending, "GUESS_SECONDS", 0.5)

    async def conversation(caller):
        await win(caller, fake)
        await until(lambda: said(fake, HEART["en-IN"][:40]), "the ending")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))


def test_a_real_case_sends_you_to_the_storyteller(monkeypatch, one_holder):
    fake = services()
    monkeypatch.setattr(ending, "GUESS_SECONDS", 0.5)
    (cases.CASES_DIR / "1210" / "ending.json").unlink()

    async def conversation(caller):
        await win(caller, fake)
        await until(lambda: said(fake, "ring Grandma now"), "the send-off")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))


def test_a_recording_replaces_the_live_voice(monkeypatch, one_holder):
    fake = services()
    monkeypatch.setattr(ending, "GUESS_SECONDS", 0.5)
    with wave.open(str(cases.CASES_DIR / "1210" / "ending-en-IN.wav"), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(24000)
        clip.writeframes(b"\x00\x10" * 24000 * 2)
    before = 0

    async def conversation(caller):
        nonlocal before
        await win(caller, fake)
        await until(lambda: said(fake, "putting you through"), "the hand-over")
        before = caller.audio
        await until(lambda: said(fake, "whole story"), "the goodbye")
        before = caller.audio - before
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))
    assert not said(fake, HEART["en-IN"][:40])
    assert before >= 70  # one second of hand-over, then two of recording, at 40 ms each


def test_running_out_of_time_is_said_kindly(monkeypatch):
    add_example()
    fake = FakeServices(heard=[], replies=[])
    whole = hosts.play_case

    async def short(code, language):
        host = await whole(code, language)
        host.minutes = 0.03
        return host

    monkeypatch.setattr(hosts, "play_case", short)

    async def conversation(caller):
        await until(lambda: said(fake, "out of time. You found 0 of the 6"), "the goodbye")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))


def test_a_silent_game_ends_with_a_goodbye(monkeypatch):
    add_example()
    fake = FakeServices(heard=[], replies=[])
    monkeypatch.setattr(call, "QUIET_SECONDS", 2)

    async def conversation(caller):
        await until(lambda: said(fake, "gone quiet, so I'll close the case"), "the goodbye")
        await until(lambda: fake.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, fake, conversation, "/play?code=1210"))


def test_the_page_hears_the_ending_only_at_the_end(monkeypatch, one_holder):
    fake = browser_services(tts_chunks=5)
    fake.decisions, fake.heard = finds_everything, [("Murugan, tell me.", "en-IN")]
    monkeypatch.setattr(ending, "GUESS_SECONDS", 0.5)
    seen = []

    async def conversation(page):
        await until(lambda: page.audio >= 5, "the opening")
        await asyncio.sleep(1.5)
        page.talking = True
        await asyncio.sleep(0.4)
        page.talking = False
        await asyncio.wait_for(page.ws.wait_closed(), 15)
        seen.extend(m for m in page.messages if m["type"] == "line")

    asyncio.run(with_browser_call(monkeypatch, fake, conversation))
    assert [m["who"] for m in seen] == ["host", "Murugan", "host", "host", "Paati", "host"]
    assert seen[0]["left"] == ["Murugan"] and not seen[0]["clues"]
    assert len(seen[1]["clues"]) == 1 and not seen[1]["left"]
    assert seen[4]["text"] == HEART["en-IN"]


@pytest.mark.parametrize("language", ["en-IN", "ta-IN", "hi-IN"])
def test_every_language_can_finish(language, example):
    g = game()
    g.language = language
    assert len(hosts.farewell(g)) == 3 and hosts.won(g).text
    assert "{" not in "".join([hosts.time_up(g).text, hosts.time_up(g, gone_quiet=True).text, *(line.text for line in hosts.farewell(g))])


def test_a_clue_the_player_talked_over_is_not_found(monkeypatch, example):
    g, messages = game(), []
    prism(monkeypatch, "Selvam", clue_5=0.9)
    ask(g, messages, "Selvam, what was in the carrier?", told=False)
    assert g.opened == [5] and not g.found
    prism(monkeypatch, "Selvam")
    ask(g, messages, "Wait.")
    assert not g.opened


def test_a_stuck_player_is_tipped(monkeypatch, example):
    g, messages = game(), []
    prism(monkeypatch, "Selvam")
    ask(g, messages, "Selvam, do you like school?")
    assert not g.tip
    ask(g, messages, "What did you eat for breakfast?")
    assert g.tip["held_by"] == "Selvam"
    assert asyncio.run(hosts.tip(g, g.tip)) == "A tip from your host. Try asking Selvam: Who gave you the lemon sweets?"
    prism(monkeypatch, "Selvam", clue_4=0.3, clue_5=0.3)
    ask(g, messages, "Who gave you sweets?")
    assert g.opened == [4] and not g.tip  # only the clue they were tipped about got easier


def test_the_wrong_person_sends_you_to_the_right_one(monkeypatch, example):
    g = game()
    prism(monkeypatch, "Selvam", clue_0=0.9)
    note = ask(g, [], "Selvam, who was on duty in the cabin?")[-1]["content"]
    assert "but Murugan does" in note and CASE["clues"][0]["fact"] not in note and not g.opened


def test_a_theory_that_asks_the_right_thing_earns_the_clue(monkeypatch, example):
    g = game()
    prism(monkeypatch, "Meenakshi", theory=0.9, clue_3=0.8)
    ask(g, [], "Akka, had he sold his watch?")
    assert g.speaker == "Meenakshi" and g.opened == [3]


def test_asking_for_a_clue_reaches_the_host_and_then_goes_back(monkeypatch, example):
    g, messages = game(), []
    prism(monkeypatch, "Meenakshi")
    ask(g, messages, "Meenakshi.")
    prompt = ask(g, messages, "Can you give me a clue?")[0]["content"]
    assert g.speaker == play.HOST and "talk to Meenakshi" in prompt
    ask(g, messages, "Where was he off to?")
    assert g.speaker == "Meenakshi"


def test_saying_a_name_never_opens_a_clue(monkeypatch, example):
    g = game()
    prism(monkeypatch, "Selvam", clue_5=0.9)
    ask(g, [], "Selvam.")
    assert not g.opened


def test_a_question_that_found_nothing_makes_the_next_one_easier(monkeypatch, example):
    g, messages = game(), []
    prism(monkeypatch, "Meenakshi", clue_2=0.24)
    ask(g, messages, "Akka, did you see anything strange?")
    assert not g.opened
    ask(g, messages, "Where was her father going?")
    assert g.opened == [2]


def test_a_phone_player_is_told_once_that_the_voices_are_ai(example):
    for language in cases.words("1210"):
        ring, browse = (asyncio.run(hosts.play_case("1210", language, told)).greeting for told in (False, True))
        assert ring.count("AI") == 1 and "AI" not in browse + line(language, "put_through")
