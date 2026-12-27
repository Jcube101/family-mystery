"""Settings, read from .env."""

import os

from dotenv import load_dotenv

load_dotenv()

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_NUMBER = os.getenv("TWILIO_NUMBER", "")

SARVAM_URL = "https://api.sarvam.ai"
STT_MODEL = "saaras:v4"
LLM_MODEL = os.getenv("LLM_MODEL") or "sarvam-105b-conversations"
VARIETY = 0.4  # discourages the AI from repeating itself (its "frequency penalty")
WRITER_MODEL = "sarvam-105b"  # slower and more careful, for turning a story into a case
TTS_MODEL = "bulbul:v4-flash"
TTS_VOICE = os.getenv("TTS_VOICE") or "aparna_en_companion"
# Voices for the characters, tried in order. The child ones were chosen by measured pitch, the rest from their labels, so listen
# to them with `python check.py voices`.
CAST_VOICES = {
    "man": ["dev_en_conversational", "mohit_hi_conversational", "gokul_ta_narration"],
    "woman": ["roopa_hi_companion", "simran_en_customer", "kavitha_te_conversation"],
    "child": ["advait_hi_character", "ashok_hi_character", "ritu_hi_kids"],
}

# Plays the storyteller at the end of a made-up case, when there is no recording. Never used for a real family's.
STORYTELLER_VOICE = os.getenv("STORYTELLER_VOICE") or "shalini_enhi_companion"

# Caps what a forgotten or unwanted call can cost.
MAX_CALL_MINUTES = float(os.getenv("MAX_CALL_MINUTES") or 10)

# Opens /switch, where the lines are opened and closed. Without a long one, that page doesn't exist.
SWITCH_PASSWORD = os.getenv("SWITCH_PASSWORD", "")
# Whether the web page shows TWILIO_NUMBER while the lines are open.
SHOW_NUMBER = (os.getenv("SHOW_NUMBER") or "yes").lower() == "yes"
# The only case a visitor to the web page can play, and how many can play at once.
BROWSER_CASE = "1210"
MAX_BROWSER_CALLS = int(os.getenv("MAX_BROWSER_CALLS") or 5)

# DEBUG prints callers' words in the server window, and to the system log when run as a service.
LOG_LEVEL = os.getenv("LOG_LEVEL") or "INFO"

# Twilio's phone audio is always 8 kHz.
PHONE_RATE = 8000

PORT = 8026


def require(*names: str) -> None:
    """Stop with a readable message if a setting is missing."""
    missing = [name for name in names if not globals()[name]]
    if missing:
        raise SystemExit(f"Missing from .env: {', '.join(missing)}")
