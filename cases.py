"""Turn a story call into a case, and keep its ending apart.

python cases.py list
python cases.py make calls/20261225-150000-000000.jsonl
python cases.py example    adds a fictional case, 1210, that is ready to play

Each case is a folder in cases/, which git ignores. case.json is what the
characters may draw on. sealed.json holds the ending, and nothing that runs a
character may open it.
"""

import argparse
import asyncio
import json
import random
import shutil
from collections import Counter
from pathlib import Path
from typing import Literal
from uuid import uuid4

from loguru import logger
from pydantic import BaseModel, ConfigDict, Field

import sarvam
from languages import code_of, language_of

CASES_DIR = Path(__file__).parent / "cases"

# A case fails its check if Prism thinks a leak is at least this likely.
LEAK = 0.5
# A character's line may come closer to the answer, since clues point that way.
SPOKEN_ANSWER = 0.8


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Character(Strict):
    name: str
    role: str
    style: str = Field(description="How they talk, in a few words")
    memories: list[str] = Field(description="What they saw or did, as they would say it: I saw, I carried. Without the ending")
    wrong_theory: str = Field(description="What they wrongly believe happened")


class Clue(Strict):
    held_by: str = Field(description="The exact name of the character who knows it")
    fact: str = Field(description="As the character would say it, starting with I, my or a name")
    unlock_when: str = Field(description="Two or three natural questions that would bring it out, starting with: Asked")
    ask: str = Field(description="One short, plain question that would bring it out, as a player would ask it. Must not give away the fact")
    origin: Literal["told", "invented"]


class PublicCase(Strict):
    title: str
    question: str = Field(description="The one question the player has to answer")
    scene: str
    storyteller: str = Field(description="What the family calls them, if they said. Otherwise: the storyteller")
    characters: list[Character]
    clues: list[Clue]
    invented: list[str] = Field(description="Every detail added that the storyteller didn't say")


class Sealed(Strict):
    answer: str = Field(description="What really happened")
    heart: str = Field(description="The detail only the storyteller should tell")


class Draft(Strict):
    case: PublicCase
    sealed: Sealed


class ReadBack(Strict):
    text: str


WRITER = """You turn a true family story, told on a phone call, into a small mystery for the storyteller's grandchild.
Speech-to-text made this transcript, so read past obvious mishearings. Write in plain English, with names in Latin script.

- `sealed.answer` is what really happened. A clever child may work it out.
- `sealed.heart` is the detail the storyteller said only they should tell. If they named none, choose the most moving one.
- Nothing in `case` may state the answer. Nothing in `case` may state the heart, hint at it or lead to it.
- Use exactly three characters who were in the story. The storyteller can't be one of them, under any name. Don't use anyone the story paints as cruel or shameful.
- Give each character two memories, a wrong theory and two clues. Together the clues point towards the answer without giving it.
- A clue's `unlock_when` must cover the plain ways a child would ask, such as "Asked who he gave it to, or whether her father was there".
- Stay close to what was told. Mark each clue "told" or "invented", and list every invented detail in `invented`.
- Invent nothing that would embarrass a real person. No crime, illness or romance unless the storyteller told it.
- `scene` is three short sentences: the place, the time and what was strange."""

READER = """You read a mystery back to the person whose true story it came from, on the phone, before their family may play it.
Write only the words to be spoken, in {language}, in its own script. Speak to them politely and simply, in at most 110 words.

Say the title, the puzzle and the three characters. Then say plainly which details were invented. If there are many, name the most important.
Don't ask a question. Don't guess at the ending or mention it. Use no lists, symbols or headings."""


def story_from(path: Path) -> list[dict]:
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return [line for line in lines if line.get("who")]


def language_from(story: list[dict]) -> str:
    """The language the storyteller mostly spoke, as a code such as ta-IN."""
    said = Counter()
    for line in story:
        if line["who"] == "caller":
            said[code_of(language_of(line["text"]))] += len(line["text"])
    return said.most_common(1)[0][0]


def structure_problem(case: PublicCase) -> str | None:
    names = {character.name for character in case.characters}
    if len(case.characters) != 3 or len(names) != 3:
        return "There must be three characters with different names."
    if any("storyteller" in name.lower() or name == case.storyteller for name in names):
        return "The storyteller must not be one of the characters."
    if not all(clue.held_by in names for clue in case.clues):
        return "Every clue must be held by one of the three characters."
    if {clue.held_by for clue in case.clues} != names:
        return "Every character must hold a clue."
    return None


async def leak_problem(case: PublicCase, sealed: Sealed) -> str | None:
    odds = await sarvam.decide(
        {"case": case.model_dump(), "answer": sealed.answer, "secret_detail": sealed.heart},
        {
            "answer": "Does the text in `case` state the `answer` outright?",
            "heart": "Does the text in `case` state or clearly hint at the `secret_detail`?",
        },
        timeout=60,
    )
    logger.info(f"Leak check: {odds}")
    if odds["heart"] >= LEAK:
        return "The case gives away the secret detail."
    if odds["answer"] >= LEAK:
        return "The case states the answer outright."
    return None


async def make(path: Path) -> str:
    """Write a case from a story call's record, and return its code."""
    story = story_from(path)
    if not any(line["who"] == "caller" for line in story):
        raise ValueError("Nobody told a story on that call.")
    told = "\n".join(
        f"{'Storyteller' if line['who'] == 'caller' else 'Host'}: {line['text']}" for line in story
    )

    material, problem = told, None
    for _ in range(2):
        draft = await sarvam.write(Draft, WRITER, material)
        problem = structure_problem(draft.case) or await leak_problem(draft.case, draft.sealed)
        if not problem:
            break
        logger.warning(f"Rewriting the case: {problem}")
        material = f"{told}\n\nYour last attempt was rejected: {problem} Fix that."

    language = language_from(story)
    # The reader is given only the public half, so it can't let the ending slip.
    read_back = await sarvam.write(
        ReadBack, READER.format(language=language), draft.case.model_dump_json()
    )

    CASES_DIR.mkdir(exist_ok=True)
    code = new_code()
    (CASES_DIR / code).mkdir()
    save(
        code,
        {
            "code": code,
            "status": "draft",
            "problem": problem,
            "language": language,
            "read_back": read_back.text,
            **draft.case.model_dump(),
        },
    )
    write_json(CASES_DIR / code / "sealed.json", {**draft.sealed.model_dump(), "from": path.name})
    return code


def new_code() -> str:
    taken = {path.name for path in CASES_DIR.glob("*")} | {"1210"}  # 1210 is the example
    free = [f"{n}" for n in range(1000, 10000) if f"{n}" not in taken]
    return random.choice(free)


def write_json(path: Path, content: dict) -> None:
    """In one step, because two games that started together once garbled a file."""
    fresh = path.with_name(f"{path.name}.{uuid4().hex}.tmp")
    fresh.write_text(json.dumps(content, ensure_ascii=False, indent=2), encoding="utf-8")
    fresh.replace(path)


def save(code: str, case: dict) -> None:
    write_json(CASES_DIR / code / "case.json", case)


def load(code: str) -> dict:
    """The public half of a case. The ending is never part of it."""
    if not (code.isascii() and code.isdigit()):
        raise KeyError(code)
    path = CASES_DIR / code / "case.json"
    if not path.exists():
        raise KeyError(code)
    return json.loads(path.read_text(encoding="utf-8"))


def words(code: str) -> dict[str, dict]:
    """A case's own words in each language, if somebody wrote them: the opening, the names and the clues.

    Only the example case has these, in words.json. Machine translation changed one of its clues.
    """
    path = CASES_DIR / code / "words.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


async def spoils(code: str, line: str) -> bool:
    """Whether a line about to be spoken would spoil the ending.

    This is the only code that opens the ending during a game, and it returns
    only yes or no. If Prism can't say in time, assume the worst.
    """
    sealed = json.loads((CASES_DIR / code / "sealed.json").read_text(encoding="utf-8"))
    state = {"line": line, "answer": sealed["answer"], "secret_detail": sealed["heart"]}
    questions = {
        "answer": "Does the `line` state the `answer`, or confirm that a guess at it is right?",
        "heart": "Does the `line` state or clearly hint at the `secret_detail`?",
    }
    try:
        odds = await sarvam.decide(state, questions, timeout=2.5)
    except Exception as error:
        logger.warning(f"Couldn't check a line, so holding it back: {error!r}")
        return True
    logger.info(f"Spoiler check: {odds}")
    return odds["answer"] >= SPOKEN_ANSWER or odds["heart"] >= LEAK


def stand_in(code: str, language: str) -> tuple[str, Path | None] | None:
    """The ending in the storyteller's words, and a recording of it if there is one.

    Only a made-up case has this, in ending.json. In a real one, nobody but the storyteller tells the ending.
    Call it only once the player has found every clue.
    """
    path = CASES_DIR / code / "ending.json"
    if not path.exists():
        return None
    endings = json.loads(path.read_text(encoding="utf-8"))
    if language not in endings:
        language = "en-IN"
    clip = path.with_name(f"ending-{language}.wav")
    return endings[language], clip if clip.exists() else None


def save_storyteller_phone(code: str, phone: str) -> None:
    """Only after they have said that they may be rung."""
    path = CASES_DIR / code / "storyteller.json"
    path.touch(mode=0o600)
    write_json(path, {"phone": phone})


def storyteller_phone(code: str) -> str | None:
    path = CASES_DIR / code / "storyteller.json"
    return json.loads(path.read_text(encoding="utf-8"))["phone"] if path.exists() else None


def ready_to_approve(case: dict) -> bool:
    return case["status"] == "draft" and not case["problem"]


def approve(code: str) -> None:
    case = load(code)
    if not ready_to_approve(case):
        raise ValueError(f"Case {code} can't be approved")
    save(code, {**case, "status": "approved"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Make and list cases.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list")
    commands.add_parser("example")
    commands.add_parser("make").add_argument("record", type=Path)
    args = parser.parse_args()
    if args.command == "example":
        shutil.copytree(Path(__file__).parent / "example", CASES_DIR / "1210", dirs_exist_ok=True)
        print(describe(load("1210")))
    elif args.command == "make":
        code = asyncio.run(make(args.record))
        print(describe(load(code)))
    else:
        for path in sorted(CASES_DIR.glob("*/case.json")):
            print(describe(load(path.parent.name)))


def describe(case: dict) -> str:
    note = f" Problem: {case['problem']}" if case["problem"] else ""
    return f"{case['code']}  {case['status']}  {case['title']}{note}"


if __name__ == "__main__":
    main()
