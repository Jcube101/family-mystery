"""Pick the language code for a sentence from the script it is written in.

Sarvam wants one language code per request, matching the main text. A Tamil
sentence with English words in it is still Tamil, so any Indian script wins.
"""

from pipecat.transcriptions.language import Language

# First and last code point of each script. Devanagari is treated as Hindi.
SCRIPTS = [
    ("\u0900", "\u097f", Language.HI_IN),
    ("\u0980", "\u09ff", Language.BN_IN),
    ("\u0a00", "\u0a7f", Language.PA_IN),
    ("\u0a80", "\u0aff", Language.GU_IN),
    ("\u0b00", "\u0b7f", Language.OR_IN),
    ("\u0b80", "\u0bff", Language.TA_IN),
    ("\u0c00", "\u0c7f", Language.TE_IN),
    ("\u0c80", "\u0cff", Language.KN_IN),
    ("\u0d00", "\u0d7f", Language.ML_IN),
]


def language_of(text: str) -> Language:
    for char in text:
        for first, last, language in SCRIPTS:
            if first <= char <= last:
                return language
    return Language.EN_IN


def code_of(language: Language) -> str:
    """Sarvam's code for a language. It writes Odia's its own way."""
    return "od-IN" if language == Language.OR_IN else str(language)


NAMES = {
    Language.EN_IN: "English",
    Language.HI_IN: "Hindi (or Marathi, if that is what they spoke)",
    Language.BN_IN: "Bengali",
    Language.PA_IN: "Punjabi",
    Language.GU_IN: "Gujarati",
    Language.OR_IN: "Odia",
    Language.TA_IN: "Tamil",
    Language.TE_IN: "Telugu",
    Language.KN_IN: "Kannada",
    Language.ML_IN: "Malayalam",
}


def language_to_follow(messages: list[str]) -> Language | None:
    """The language to reply in, given everything the caller has said, oldest first.

    A message of one or two words, such as "Okay", doesn't change it.
    """
    following = None
    for message in messages:
        words = message.split()
        indian = [language_of(word) for word in words if language_of(word) != Language.EN_IN]
        spoken = max(set(indian), key=indian.count) if len(indian) * 3 >= len(words) and indian else Language.EN_IN
        if len(words) >= 3 or following is None:
            following = spoken
    return following


def with_language_note(messages: list[dict], said: list[str] | None = None) -> list[dict]:
    """Copy a conversation, noting on its last line which language to reply in.

    Left to itself, the model has answered Hindi in Tamil. `said` is everything
    the caller has said, if `messages` holds only part of it.
    """
    if not messages or messages[-1]["role"] != "user":
        return messages
    said = said or [message["content"] for message in messages if message["role"] == "user"]
    name = NAMES[language_to_follow(said)]
    mixing = "" if name == "English" else ", mixing in English words only if they do"
    note = f"[Reply in {name}{mixing}. If they ask for another language, use that.]"
    return [*messages[:-1], {"role": "user", "content": f"{messages[-1]['content']}\n\n{note}"}]
