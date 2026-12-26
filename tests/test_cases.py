"""Making a case from a fictional story, with stand-ins for Sarvam."""

import asyncio
import json

import pytest

import cases
import sarvam
from cases import Character, Clue, Draft, PublicCase, ReadBack, Sealed

NAMES = ["Selvam", "Kamala", "Raju"]
HEART = "She had been giving her own lunch away."


def draft(**changes):
    case = PublicCase(
        title="The Missing Tiffin",
        question="Who took the tiffin?",
        scene="A school. A hot day. An empty hook.",
        storyteller="Paati",
        characters=[
            Character(name=n, role="r", style="s", memories=["a", "b"], wrong_theory="t") for n in NAMES
        ],
        clues=[Clue(held_by=n, fact="f", unlock_when="u", ask="a", origin="told") for n in NAMES],
        invented=["the hook"],
    )
    return Draft(case=case.model_copy(update=changes), sealed=Sealed(answer="Paati did.", heart=HEART))


@pytest.fixture
def story(monkeypatch, tmp_path):
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path / "cases")
    path = tmp_path / "story.jsonl"
    lines = [
        {"who": "ai", "text": "And then?"},
        {"heard": "x", "language": "ta-IN"},
        {"who": "caller", "text": "ஒரு நாள் tiffin காணாம போச்சு."},
        {"who": "caller", "text": "Yes."},
    ]
    path.write_text("\n".join(json.dumps(line) for line in lines), encoding="utf-8")
    return path


def stand_in(monkeypatch, drafts, odds):
    asked = []

    async def write(shape, instructions, material):
        asked.append((shape, instructions, material))
        return ReadBack(text="கதை") if shape is ReadBack else drafts.pop(0)

    async def decide(state, questions, timeout):
        return odds.pop(0)

    monkeypatch.setattr(sarvam, "write", write)
    monkeypatch.setattr(sarvam, "decide", decide)
    return asked


SAFE, LEAKY = {"answer": 0.1, "heart": 0.1}, {"answer": 0.1, "heart": 0.8}


def test_the_ending_is_kept_apart(monkeypatch, story):
    asked = stand_in(monkeypatch, [draft()], [SAFE])
    code = asyncio.run(cases.make(story))
    folder = cases.CASES_DIR / code
    assert HEART not in (folder / "case.json").read_text(encoding="utf-8")
    assert json.loads((folder / "sealed.json").read_text(encoding="utf-8"))["heart"] == HEART
    case = cases.load(code)
    assert (case["status"], case["problem"], case["language"]) == ("draft", None, "ta-IN")
    shape, instructions, material = asked[-1]
    assert shape is ReadBack and "ta-IN" in instructions and HEART not in material


def test_a_leak_is_rewritten_once(monkeypatch, story):
    asked = stand_in(monkeypatch, [draft(), draft()], [LEAKY, SAFE])
    assert cases.load(asyncio.run(cases.make(story)))["problem"] is None
    assert "gives away" in asked[1][2]


def test_a_case_that_still_leaks_stays_shut(monkeypatch, story):
    stand_in(monkeypatch, [draft(), draft()], [LEAKY, LEAKY])
    code = asyncio.run(cases.make(story))
    assert not cases.ready_to_approve(cases.load(code))
    with pytest.raises(ValueError):
        cases.approve(code)


def test_a_case_with_the_wrong_cast_is_a_problem():
    assert cases.structure_problem(draft().case) is None
    assert cases.structure_problem(draft(characters=[]).case)
    assert "storyteller" in cases.structure_problem(draft(storyteller="Raju").case)


@pytest.mark.parametrize("code", ["../x", "", "0", "12/3"])
def test_odd_codes_find_nothing(monkeypatch, tmp_path, code):
    monkeypatch.setattr(cases, "CASES_DIR", tmp_path)
    with pytest.raises(KeyError):
        cases.load(code)
