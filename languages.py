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
