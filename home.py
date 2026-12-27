"""The call home: rings the storyteller and connects them to the player who found every clue.

The player's call leaves the AI, so nobody but Twilio carries what the two of them say. The app doesn't hear it
or record it. The storyteller must press a key first, or a voicemail could be told that the family has arrived.
"""

import asyncio
import hashlib
from pathlib import Path

from loguru import logger
from twilio.rest import Client
from twilio.twiml.voice_response import Dial, Gather, VoiceResponse

import cases
import config
import sarvam
from lines import line as line_in

SAID_DIR = Path(__file__).parent / "calls" / "said"
LINES = ("home_hello", "home_missed")

# Caps what one call home can cost.
MOST_SECONDS = 60 * 60
RING_SECONDS = 30


def url(address: str, step: str, language: str) -> str:
    """Later steps go through /play, so a tunnel that already lets that through needs no change."""
    return f"https://{address}/play?step={step}&language={language}"


def said_url(address: str, line: str, language: str) -> str:
    return f"https://{address}/web/said/{language}/{line}.wav"


def dial(address: str, language: str, phone: str) -> str:
    """What the player's call does next."""
    reply = VoiceResponse()
    ring = Dial(
        caller_id=config.TWILIO_NUMBER, timeout=RING_SECONDS, time_limit=MOST_SECONDS, action=url(address, "after", language)
    )
    ring.number(phone, url=url(address, "answered", language))
    reply.append(ring)
    return str(reply)


async def connect(call_sid: str, address: str, code: str, language: str) -> None:
    """Take the player's call away from the AI, and ring the storyteller."""
    phone = cases.storyteller_phone(code)
    if not phone:
        raise ValueError("The storyteller hasn't agreed to be rung")
    # Have the words ready, so that nobody picks up to silence.
    await asyncio.gather(*(said(line, language) for line in LINES))
    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    await asyncio.to_thread(client.calls(call_sid).update, twiml=dial(address, language, phone))
    logger.info(f"Ringing the storyteller of case {code}")


def next_step(step: str, form: dict, address: str, language: str) -> str | None:
    """What Twilio should do at a later point in the call home."""
    reply = VoiceResponse()
    if step == "answered":  # the storyteller has picked up
        gather = Gather(num_digits=1, timeout=8, action=url(address, "join", language))
        gather.play(said_url(address, "home_hello", language), loop=2)
        reply.append(gather)
        reply.hangup()
    elif step == "join":
        pass  # with nothing left to do, Twilio connects the two of them
    elif step == "after":  # the storyteller has hung up, or never joined
        if form.get("DialBridged", "").lower() != "true":
            reply.play(said_url(address, "home_missed", language))
        reply.hangup()
    else:
        return None
    return str(reply)


async def said(line: str, language: str) -> bytes:
    """One of our fixed lines in the host's voice. Made once, then kept."""
    text = line_in(language, line)
    name = hashlib.sha256(f"{config.TTS_MODEL} {config.TTS_VOICE} {text}".encode()).hexdigest()[:16]
    path = SAID_DIR / f"{name}.wav"
    if not path.exists():
        sound = await sarvam.speak(text, language)
        SAID_DIR.mkdir(parents=True, exist_ok=True)
        path.write_bytes(sound)
    return path.read_bytes()
