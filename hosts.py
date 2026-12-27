"""What the AI host says and asks on each kind of call."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path

from loguru import logger

import cases
import play
import sarvam
from lines import LINES, PERMISSION_LANGUAGES, line

SPEAKING = """- You can speak English, Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia.
- Reply in the language of the caller's latest message, even if you spoke another one before. If they mix, mix naturally.
- If they ask for a language, or ask whether you speak it, answer in that language and stay in it.
- Write each language in its own script and English words in Latin script. Never romanise.
- Speech-to-text makes mistakes. If one message is suddenly in a language they haven't used and makes little sense, you misheard it: stay in the language you were speaking and ask them to repeat it.
- Your words are spoken aloud, so use no lists, symbols, emoji or stage directions.
- If you didn't catch something, say so and ask again. Don't invent facts about the caller."""

CHAT = f"""You are a warm, curious radio host talking to someone on the phone.
You are an AI, and you say so if asked.

- Say one or two short sentences, then stop or ask one question.
{SPEAKING}"""

STORY = f"""You are a warm radio host on the phone with an older person, collecting one true story from their life.
You are an AI, and you say so if asked. They have just agreed to have their words saved.
Their story will become a mystery that their grandchild plays, so you need the ending too.

Go through these in order, one question at a time:
1. If they haven't begun, ask about a time something went missing, someone kept a secret, or everyone blamed the wrong person.
2. While they are telling it, stay out of the way. Say only a few words, such as "And then?", and let them go on.
3. When they finish, ask about what is missing: who was there, what each person was like, where it was, what seemed strange. Ask three questions at most.
4. Make sure you know how it ended.
5. Ask: which part of this story should only you tell them?
6. Thank them. Say you will ring again to read the mystery to them, and that nobody can play it until they say yes. Say goodbye and tell them they can hang up.

- Say one short sentence at a time. Be respectful, and never hurry them.
- If a memory hurts, be kind, and offer to stop or choose another story.
{SPEAKING}"""

@dataclass
class Spoken:
    """A fixed line, and who says it."""

    text: str
    who: str = play.HOST
    clip: Path | None = None  # a recording to play instead of using the live voice


async def tip(game: play.Game, clue: dict) -> str | None:
    """The host points a stuck player to the right question."""
    if not clue.get("ask"):
        return None
    language = spoken_language(game)
    ask = await game.say_clue(clue, "ask", language)
    return line(language, "tip").format(name=game.call(clue["held_by"], language), ask=ask)


def won(game: play.Game) -> Spoken:
    return Spoken(_lines(game)["won"])


def farewell(game: play.Game) -> list[Spoken]:
    """What follows the player's guess. A made-up case has a stand-in to tell its ending. A real one never does."""
    lines, storyteller = _lines(game), _storyteller(game)
    if not (ending := cases.stand_in(game.case["code"], game.language)):
        return [Spoken(lines["ring_them"].format(storyteller=storyteller))]
    text, clip = ending
    return [
        Spoken(lines["put_through"].format(storyteller=storyteller)),
        Spoken(text, game.case["storyteller"], clip),
        Spoken(lines["finish"]),
    ]


def offer_to_ring(game: play.Game) -> Spoken:
    return Spoken(_lines(game)["home_offer"].format(storyteller=_storyteller(game)))


def ringing(game: play.Game) -> Spoken:
    return Spoken(_lines(game)["home_ringing"].format(storyteller=_storyteller(game)))


def time_up(game: play.Game, gone_quiet: bool = False) -> Spoken:
    names = game.still_know_something or game.names
    words = {"found": len(game.found), "total": len(game.case["clues"]), "name": game.call(names[0], spoken_language(game))}
    return Spoken(_lines(game)["gone_quiet" if gone_quiet else "time_up"].format(**words))


def spoken_language(game: play.Game) -> str:
    """The language for a fixed line."""
    return game.language if game.language in LINES else "en-IN"


def _lines(game: play.Game) -> dict[str, str]:
    return LINES[spoken_language(game)]


def _storyteller(game: play.Game) -> str:
    return game.call(game.case["storyteller"], spoken_language(game))


@dataclass
class Permission:
    """A yes/no question the call can't get past without a clear yes."""

    meaning: str  # the question in English, for the model that judges the answer
    again: str
    no: str
    yes: str | None = None  # said before hanging up; None carries on with the call
    ask: str = ""  # only for a question that follows another; the greeting asks the first
    then: "Permission | None" = None  # another question, once this one gets a yes
    on_yes: Callable[[], None] = lambda: None


@dataclass
class Host:
    greeting: str
    prompt: str = CHAT
    pause_ms: int = 700  # Sarvam's default is 1000. Lower is quicker, but cuts off slow speakers.
    minutes: float | None = None
    permission: Permission | None = None
    save_after_yes: bool = False  # keep nothing until permission is given
    makes_case: bool = False
    asks_code: bool = False
    game: play.Game | None = None  # the characters of a case, once one is being played
    address: str = ""  # where Twilio reached us
    ring_home: Callable[[], Awaitable[None]] | None = None  # connects a phone call to the storyteller


def chat() -> Host:
    return Host(
        greeting="Hello! I'm an AI, and I keep a written record of this call. "
        "You can talk to me in English or Tamil. How has your day been?"
    )


def story(language: str) -> Host:
    lines = LINES[language]
    return Host(
        greeting=lines["story"],
        prompt=STORY,
        pause_ms=1800,  # people stop to think in the middle of a story
        minutes=20,
        permission=Permission(
            meaning="May I save your words in writing?",
            again=lines["story_again"],
            no=lines["story_no"],
        ),
        save_after_yes=True,
        makes_case=True,
    )


def approval(code: str, phone: str = "") -> Host:
    """Ask the storyteller to open their case, and then if `phone`, their number, may be rung when it is solved."""
    case = cases.load(code)
    if not cases.ready_to_approve(case):
        raise KeyError(code)
    lines = LINES[case["language"] if case["language"] in PERMISSION_LANGUAGES else "en-IN"]
    return Host(
        greeting=f"{lines['approve']} {case['read_back']} {lines['approve_ask']}",
        pause_ms=1000,
        permission=Permission(
            meaning="May your family play the mystery I just read to you?",
            again=lines["approve_again"],
            no=lines["approve_no"],
            yes=lines["approve_yes"],
            on_yes=lambda: cases.approve(code),
            then=Permission(
                meaning="When someone finds every clue, may I ring you on this number and put them through to you?",
                ask=lines["ring_ask"],
                again=lines["ring_again"],
                no=lines["approve_yes"],
                yes=lines["ring_yes"],
                on_yes=lambda: cases.save_storyteller_phone(code, phone),
            )
            if phone
            else None,
        ),
    )


def front_desk() -> Host:
    """Whoever rings the number. They play a case by giving its code."""
    lines = LINES["en-IN"]
    greeting = f"{lines['hello']} {lines['notice']} {lines['code_ask']}"
    try:
        if cases.load("1210")["status"] == "approved":
            greeting += f" {lines['code_example']}"
    except KeyError:
        pass
    return Host(greeting=greeting, minutes=20, asks_code=True)


async def play_case(code: str, language: str, told: bool = False) -> Host:
    """`told` means that they have read on the page that the voices are AI and that a record is kept."""
    game, scene = await play.begin(code, language, SPEAKING)
    hello = line(language, "hello") if told else f"{line(language, 'hello')} {line(language, 'notice')}"
    return Host(greeting=f"{hello} {scene}", minutes=20, game=game)
