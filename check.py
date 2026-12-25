"""Check your keys and hear the voice, without making a call.

python check.py
python check.py voices    hear every voice the characters can have

Asks Sarvam to say one English, one Tamil and one mixed line, then sends the
sound back to Sarvam to see what it hears. It costs a few paise.
"""

import asyncio
import base64
import json
import sys
import time
import wave
from pathlib import Path
from urllib.parse import urlencode

import websockets
from openai import AsyncOpenAI
from twilio.rest import Client

import config
import hosts
import sarvam
from call import PERMISSION_QUESTIONS, judge
from languages import language_of

LINES = [
    "Hello, can you hear me clearly?",
    "வணக்கம், நீங்க எப்படி இருக்கீங்க?",
    "Selvam, அந்த carrier-ல என்ன இருந்துச்சு?",
]
SAMPLES = Path(__file__).parent / "calls"
KEY = {"api-subscription-key": config.SARVAM_API_KEY}


async def speak(text: str, voice: str = config.TTS_VOICE) -> tuple[bytes, float]:
    """Return the audio and the seconds until the first of it arrived."""
    url = f"wss://api.sarvam.ai/text-to-speech/ws?model={config.TTS_MODEL}&send_completion_event=true"
    audio, first = b"", 0.0
    async with websockets.connect(url, additional_headers=KEY) as ws:
        settings = {
            "target_language_code": str(language_of(text)),
            "speaker": voice,
            "speech_sample_rate": str(config.PHONE_RATE),
            "output_audio_codec": "linear16",
            "min_buffer_size": 30,
            "model": config.TTS_MODEL,
        }
        await ws.send(json.dumps({"type": "config", "data": settings}))
        started = time.monotonic()
        await ws.send(json.dumps({"type": "text", "data": {"text": text}}))
        await ws.send(json.dumps({"type": "flush"}))
        async for raw in ws:
            message = json.loads(raw)
            if message["type"] == "audio":
                first = first or time.monotonic() - started
                audio += base64.b64decode(message["data"]["audio"])
            elif message["type"] == "error":
                raise RuntimeError(message["data"]["message"])
            elif message.get("data", {}).get("event_type") == "final":
                break
    if not audio:
        raise RuntimeError("Sarvam sent no audio")
    return audio, first


async def listen(audio: bytes) -> tuple[str, str]:
    """Return the words Sarvam hears and the language it detects."""
    query = urlencode(
        {
            "language_code": "auto",
            "model": config.STT_MODEL,
            "mode": "codemix",
            "stream_type": "fast",
            "encoding": "linear16",
            "sample_rate": config.PHONE_RATE,
        }
    )
    words, language = [], "?"
    async with websockets.connect(
        f"wss://api.sarvam.ai/speech-to-text-realtime/ws?{query}", additional_headers=KEY
    ) as ws:

        async def talk():
            sound = audio + b"\0" * config.PHONE_RATE * 2 * 2  # then two seconds of quiet
            for start in range(0, len(sound), 1600):  # 100 ms at a time, as a call would
                chunk = base64.b64encode(sound[start : start + 1600]).decode()
                await ws.send(json.dumps({"event": "audio_input", "audio": chunk}))
                await asyncio.sleep(0.1)
            await ws.send(json.dumps({"event": "end"}))

        talking = asyncio.create_task(talk())
        async for raw in ws:
            message = json.loads(raw)
            if message["event"] == "transcript.final" and message.get("text"):
                words.append(message["text"])
                language = message.get("language", language)
            elif message["event"] == "error":
                raise RuntimeError(message.get("message"))
            elif message["event"] == "session.end":
                break
        await talking
    return " ".join(words), language


async def check_voice(number: int, line: str) -> str:
    audio, first = await speak(line)
    path = save(audio, f"voice-{number}.wav")
    heard, language = await listen(audio)
    return f"\n    said   {line}\n    heard  {heard} ({language})\n    first sound after {first:.2f}s, saved to calls/{path.name}"


def save(audio: bytes, name: str) -> Path:
    SAMPLES.mkdir(exist_ok=True)
    path = SAMPLES / name
    with wave.open(str(path), "wb") as file:
        file.setnchannels(1)
        file.setsampwidth(2)
        file.setframerate(config.PHONE_RATE)
        file.writeframes(audio)
    return path


async def audition(voice: str) -> str:
    audio, _ = await speak("Yes, I was there that evening. அன்னைக்கு என்ன நடந்துச்சுன்னு எனக்கு நல்லா ஞாபகம் இருக்கு.", voice)
    return f"saved to calls/{save(audio, f'cast-{voice}.wav').name}"


async def check_brain() -> str:
    client = AsyncOpenAI(
        api_key=config.SARVAM_API_KEY, base_url="https://api.sarvam.ai/v1", default_headers=KEY
    )
    started = time.monotonic()
    reply = await client.chat.completions.create(
        model=config.LLM_MODEL,
        max_tokens=200,
        messages=[
            {"role": "system", "content": hosts.CHAT},
            {"role": "user", "content": "இன்னைக்கு நான் beach-க்கு போனேன்."},
        ],
    )
    return f"{reply.choices[0].message.content} ({time.monotonic() - started:.2f}s)"


ANSWERS = [
    ("Yes, that's fine.", "yes"),
    ("சரிம்மா, பண்ணிக்கோ.", "yes"),
    ("ஆமா.", "yes"),
    ("வேண்டாம்ப்பா, இப்போ வேண்டாம்.", "no"),
    ("எதுக்கு கேக்குறீங்க?", "unclear"),
]


async def check_permission() -> str:
    """Show whether Prism is sure enough about how people really say yes."""
    results = ""
    for answer, expected in ANSWERS:
        odds = await sarvam.decide(
            {"question": "May I save your words in writing?", "answer": answer}, PERMISSION_QUESTIONS
        )
        results += f"\n    {judge(odds):8} expected {expected:8} {answer}  {odds}"
    return results


async def check_twilio() -> str:
    client = Client(config.TWILIO_ACCOUNT_SID, config.TWILIO_AUTH_TOKEN)
    account = await asyncio.to_thread(client.api.accounts(config.TWILIO_ACCOUNT_SID).fetch)
    numbers = await asyncio.to_thread(
        client.incoming_phone_numbers.list, phone_number=config.TWILIO_NUMBER, limit=1
    )
    if not numbers:
        raise RuntimeError("TWILIO_NUMBER isn't on this account")
    return f"{account.type} account, calls go to {numbers[0].voice_url or 'nowhere yet'}"


async def main() -> None:
    if sys.argv[1:] == ["voices"]:
        config.require("SARVAM_API_KEY")
        cast = [voice for voices in config.CAST_VOICES.values() for voice in voices]
        await report([(voice, audition(voice)) for voice in cast])
        return
    config.require("SARVAM_API_KEY", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN", "TWILIO_NUMBER")
    checks = [("Twilio", check_twilio()), ("Reply", check_brain()), ("Permission", check_permission())]
    checks += [(f"Voice {i}", check_voice(i, line)) for i, line in enumerate(LINES, 1)]
    await report(checks)


async def report(checks: list) -> None:
    for name, check in checks:
        try:
            print(f"OK    {name}: {await asyncio.wait_for(check, 40)}")
        except Exception as error:
            print(f"FAIL  {name}: {type(error).__name__}: {error}")


if __name__ == "__main__":
    asyncio.run(main())
