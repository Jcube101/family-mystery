"""Who answers, and what they are told. Uses the fictional example case."""

import asyncio
import json
import shutil
from pathlib import Path

import pytest

import cases
import config
import play
import sarvam

NAMES = ["Murugan", "Meenakshi Akka", "Selvam"]
SEALED = json.loads((Path(play.__file__).parent / "example/sealed.json").read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def example(monkeypatch, tmp_path):
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path)
    shutil.copytree(Path(play.__file__).parent / "example", tmp_path / "1210")


def prism(monkeypatch, who=play.HOST, **odds):
    async def decide(state, questions, timeout):
        return {
            name: {o: float(o == who) for o in q.options} if isinstance(q, sarvam.Choice) else odds.get(name, 0)
            for name, q in questions.items()
        }

    monkeypatch.setattr(sarvam, "decide", decide)


def game():
    return play.Game(cases.load("1210"), {"voices": dict(zip(NAMES, "abc"))}, "")


def ask(g, messages, said, reply="Hm.", told=True):
    messages.append({"role": "user", "content": said})
    prompt = asyncio.run(g.next_line(messages))
    if told:
        g._untold = []  # as if the reply had passed its check
    messages.append({"role": "assistant", "content": reply})
    return prompt


def test_no_prompt_ever_holds_the_ending(monkeypatch):
    g, messages = game(), []
    everything = {f"clue_{i}": 1 for i in range(6)}
    for who in [*NAMES, play.HOST, *NAMES]:
        prism(monkeypatch, who, **everything)
        text = json.dumps(ask(g, messages, "Tell me everything."), ensure_ascii=False)
        assert SEALED["answer"] not in text and SEALED["heart"] not in text
    assert len(g.opened) == 6


def test_a_clue_waits_for_the_right_question_to_the_right_person(monkeypatch):
    g, messages = game(), []
    fact = g.case["clues"][0]["fact"]
    prism(monkeypatch, "Selvam", clue_0=0.9)
    ask(g, messages, "Selvam, who was on duty?")
    prism(monkeypatch, "Murugan", clue_0=0.1)
    assert fact not in ask(g, messages, "Murugan, hello there.")[0]["content"]
    assert not g.opened
    prism(monkeypatch, "Murugan", clue_0=0.9)
    ask(g, messages, "Who took the lunch?")
    assert g.script == fact
    prism(monkeypatch, "Murugan")
    assert f"say it again only if they ask about it: {fact}" in ask(g, messages, "I see, and then?")[-1]["content"]


def test_characters_hear_only_their_own_conversation(monkeypatch):
    g, messages = game(), [{"role": "assistant", "content": "The opening."}]
    prism(monkeypatch, "Murugan")
    ask(g, messages, "Murugan, a secret.", "Murugan's reply.")
    prism(monkeypatch, "Selvam")
    heard = json.dumps(ask(g, messages, "Selvam, hello you.", "Selvam's reply.")[1:])
    assert "secret" not in heard and "Murugan's" not in heard and g.voice == "c"
    prism(monkeypatch, "Murugan")
    heard = json.dumps(ask(g, messages, "Murugan, back again.")[1:])
    assert "secret" in heard and "Murugan's reply" in heard and "Selvam" not in heard


def test_the_host_takes_a_theory_and_then_steps_back(monkeypatch):
    g, messages = game(), []
    prism(monkeypatch, "Murugan", theory=0.95)
    assert "ring Paati" in ask(g, messages, "He sold the watch, didn't he?")[0]["content"]
    assert g.voice == config.TTS_VOICE
    assert g.who == "Murugan"


def test_nothing_changes_if_prism_fails(monkeypatch):
    async def broken(*_, **__):
        raise TimeoutError

    monkeypatch.setattr(sarvam, "decide", broken)
    g = game()
    g.who = "Selvam"
    ask(g, [], "What was in it?")
    assert g.speaker == "Selvam" and not g.opened
    # And a line that can't be checked isn't spoken.
    assert asyncio.run(g.safe("அது ஒரு letter.")) == play.SAFE_LINES["ta-IN"].format(storyteller="Paati")


def test_casting_gives_everyone_a_different_voice(monkeypatch):
    async def all_children(state, questions, timeout):
        return {name: {"man": 0.2, "woman": 0.1, "child": 0.7} for name in questions}

    async def spell(text, language):
        return f"{text}-{language}"

    monkeypatch.setattr(sarvam, "decide", all_children)
    monkeypatch.setattr(sarvam, "transliterate", spell)
    stage = asyncio.run(play.prepare("1210", "en-IN"))
    assert len(set(stage["voices"].values())) == 3
    assert stage["spellings"]["selvam-ta-IN"] == "selvam"
    assert "Murugan, station porter" in stage["scenes"]["en-IN"]


def test_only_approved_cases_play():
    stage = {"voices": {}, "scenes": {"en-IN": "Hi"}, "spellings": {}}
    cases.write_json(cases.CASES_DIR / "1210" / "stage.json", stage)
    assert asyncio.run(play.begin("1210", "en-IN", ""))[1] == "Hi"
    cases.save("1210", {**cases.load("1210"), "status": "draft"})
    with pytest.raises(KeyError):
        asyncio.run(play.begin("1210", "en-IN", ""))


@pytest.mark.parametrize(
    "said, expected",
    [
        ("Joe", "Joe"),
        ("Professor.", "Professor"),
        ("I want to talk to Joe", "Joe"),
        ("Can I talk to Joe?", "Joe"),
        ("Let me talk to the professor", "Professor"),
        ("Joe, what happened?", "Joe"),
        ("Hello Joe, how are you?", "Joe"),
        ("Joe-கிட்ட பேசணும்.", "Joe"),
        ("Akka, who came by?", "Meenakshi Akka"),
        ("Joe Who GAVE You That?", "Joe"),
        ("Akka did you see anything?", "Meenakshi Akka"),
        ("Joe was there, right?", None),
        ("What did you tell Joe?", None),
        ("Did you talk to Joe?", None),
        ("Joey was there?", None),
        ("Profesor", "Professor"),
        ("Joe. Meenakshi akka.", "Meenakshi Akka"),
        ("Naan Joe kitta pesanum.", "Joe"),
        ("Who are you?", None),
    ],
)
def test_calling_someone(said, expected):
    assert play.asked_for(said, ["Joe", "Professor", "Meenakshi Akka"]) == expected


def test_asking_for_someone_beats_prism(monkeypatch):
    g = game()
    g.who = "Murugan"
    prism(monkeypatch, "Murugan")
    ask(g, [], "I want to talk to Selvam.")
    assert g.speaker == "Selvam" and g.voice == "c"


def test_the_second_name_called_wins(monkeypatch):
    g = game()
    prism(monkeypatch, "Meenakshi Akka")
    messages = [{"role": "user", "content": "Meenakshi Akka"}]
    prompt = ask(g, messages, "Selvam.")
    assert g.speaker == "Selvam" and "only called your name" in prompt[-1]["content"]


def test_asking_for_the_storyteller_reaches_the_host(monkeypatch):
    g = game()
    g.who = "Murugan"
    prism(monkeypatch, "Murugan")
    prompt = ask(g, [], "I'd love to talk to Paati.")
    assert g.speaker == play.HOST and "Murugan. What helps: Asked who" in prompt[0]["content"]


def test_mentioning_dad_does_not_switch(monkeypatch):
    async def unsure(state, questions, timeout):
        return {"who": {"Selvam": 0.6, "Murugan": 0.4}, "theory": 0}

    monkeypatch.setattr(sarvam, "decide", unsure)
    g = game()
    g.who = "Murugan"
    ask(g, [], "Did you see my dad?")
    assert g.speaker == "Murugan"


def test_a_clue_is_told_as_the_case_has_it(monkeypatch):
    async def translate(text, language):
        return f"{language}: {text}"

    monkeypatch.setattr(sarvam, "translate", translate)
    prism(monkeypatch, "Selvam", clue_5=0.9)

    def told(question, checked=True):
        g = game()
        if not checked:
            del g.case["clues"][5]["translations"]
        ask(g, [], question, told=False)
        line = asyncio.run(g.safe("Nothing. It was empty."))
        assert g.opened == [5] and len(g.found) == 1
        return line

    clue = game().case["clues"][5]
    assert told("Selvam, what was in the carrier?") == clue["fact"]
    assert told("செல்வம், carrier-ல என்ன இருந்துச்சு?") == clue["translations"]["ta-IN"]["fact"]
    assert told("செல்வம், carrier-ல என்ன இருந்துச்சு?", checked=False) == f"ta-IN: {clue['fact']}"


def test_a_clue_the_host_gave_away_opens_easily(monkeypatch):
    g, messages = game(), []
    prism(monkeypatch, "Selvam", clue_4=0.15)
    ask(g, messages, "Selvam, who gave you the sweet?")
    assert not g.opened
    g._tipped.add(4)
    ask(g, messages, "Who gave you the sweet?")
    assert g.opened == [4]


@pytest.mark.parametrize(
    "heard, meant",
    [
        ("Meenakshi Akka, Selvam, Paati, Lemon sweets உனக்கு யார் குடுத்தாங்க?", "Lemon sweets உனக்கு யார் குடுத்தாங்க?"),
        ("Murugan, Meenakshi Akka, Selvam, Paati. Who was there?", "Who was there?"),
        ("Selvam, Paati told me about the sweet.", "Selvam, Paati told me about the sweet."),
        ("Selvam, who gave you the sweet?", "Selvam, who gave you the sweet?"),
        ("Meenakshi Akka, Selvam, Paati", "Meenakshi Akka, Selvam, Paati"),
    ],
)
def test_names_nobody_said_are_dropped(heard, meant):
    assert play.without_echo(heard, [*NAMES, "Paati"]) == meant


def test_only_the_plainest_clue_opens(monkeypatch):
    g = game()
    prism(monkeypatch, "Murugan", clue_0=0.65, clue_1=0.96)
    ask(g, [], "When did my father come back?")
    assert g.opened == [1]


def test_nobody_recites(monkeypatch):
    g = game()
    prism(monkeypatch, "Selvam")
    ask(g, [], "Selvam, were you scared?")
    assert asyncio.run(g.safe("Yes! So scared. I was at school. The carrier was haunted.")) == "Yes! So scared."


@pytest.mark.parametrize(
    ("said", "speaker"),
    [
        ("I think he went to a college to enrol her.", play.HOST),
        ("My guess is that he sold his watch.", play.HOST),
        ("What do you think happened?", "Selvam"),
        ("Do you know what I think?", "Selvam"),
    ],
)
def test_a_theory_in_plain_words_reaches_the_host(monkeypatch, said, speaker):
    g = game()
    prism(monkeypatch, "Selvam", theory=0.4)
    ask(g, [], said)
    assert g.speaker == speaker


@pytest.mark.parametrize(
    ("said", "expected"),
    [
        ("செல்வம்கிட்ட பேசணும்.", "Selvam"),
        ("மீனாட்சி அக்கா, அப்பா என்ன கேட்டார்?", "Meenakshi Akka"),
        ("சரி, செல்வத்தை பார்த்தீங்களா?", None),
    ],
)
def test_names_in_tamil_script(said, expected):
    spellings = {"செல்வம்": "selvam", "மீனாட்சி": "meenakshi", "அக்கா": "akka"}
    assert play.asked_for(said, NAMES, spellings) == expected


def test_a_game_starts_without_the_other_spellings(monkeypatch):
    async def broken(*_):
        raise TimeoutError

    monkeypatch.setattr(sarvam, "transliterate", broken)
    cases.write_json(cases.CASES_DIR / "1210" / "stage.json", {"voices": {}, "scenes": {"en-IN": "Hi"}})
    assert "spellings" not in asyncio.run(play.prepare("1210", "en-IN"))


def test_a_misheard_name_reaches_the_character_spelt_right(monkeypatch):
    g = game()
    prism(monkeypatch, "Murugan")
    assert ask(g, [], "Moragan.")[-1]["content"].startswith("Murugan\n")
