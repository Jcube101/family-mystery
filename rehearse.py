"""Play the web page's case out loud, with an AI voice as the player. Costs Sarvam credit, like a real call.

python rehearse.py example/questions.txt
python rehearse.py example/questions.txt --language ta-IN --address https://your-address

Each line of the file is spoken into a real browser call, so this covers hearing, thinking and speaking.
It needs server.py running. What our side said is saved as sound in calls/, to listen to.
"""

import argparse
import asyncio
import io
import json
import time
import wave
from pathlib import Path
from urllib.parse import urlsplit

import aiohttp

import config
import sarvam
from browser import HEAR_RATE, SPEAK_RATE
from languages import code_of, language_of

TICK = 0.04
# Speech counts as over once no sound has come for this long.
QUIET = 1.2
# Give up on a reply after this long.
PATIENCE = 25


class Player:
    def __init__(self, ws: aiohttp.ClientWebSocketResponse):
        self.ws, self.sound, self.to_say = ws, bytearray(), b""
        self.lines = 0
        self.last_sound = self.last_line = self.started = time.monotonic()
        self.clues = 0

    def note(self, text: str) -> None:
        print(f"{time.monotonic() - self.started:6.1f}s  {text}", flush=True)

    async def listen(self) -> None:
        async for message in self.ws:
            if message.type == aiohttp.WSMsgType.BINARY:
                self.sound += message.data
                self.last_sound = time.monotonic()
            elif message.type == aiohttp.WSMsgType.TEXT:
                told = json.loads(message.data)
                if told["type"] == "heard":
                    self.note(f"HEARD {told['text']}")
                elif told["type"] == "line":
                    self.lines += 1
                    self.last_line = time.monotonic()
                    self.clues = len(told["clues"])
                    self.note(f"{told['who']}: {told['text']}  [{self.clues} clues]")

    async def microphone(self) -> None:
        size = int(HEAR_RATE * TICK) * 2
        due = time.monotonic()
        while not self.ws.closed:
            now, self.to_say = self.to_say[:size], self.to_say[size:]
            await self.ws.send_bytes(now.ljust(size, b"\0"))
            due += TICK
            await asyncio.sleep(max(0, due - time.monotonic()))

    async def quiet(self, lines: int) -> bool:
        """Wait for a new line to be said in full. Returns False if none came."""
        start = time.monotonic()
        while not self.ws.closed:
            now = time.monotonic()
            # The words come before their sound, so a silence from before them doesn't count.
            spoken = self.last_sound > self.last_line or now - self.last_line > PATIENCE
            if self.lines > lines and spoken and now - self.last_sound > QUIET:
                return True
            if self.lines == lines and now - start > PATIENCE:
                return False
            await asyncio.sleep(0.05)
        return False


async def question(text: str) -> bytes:
    with wave.open(io.BytesIO(await sarvam.speak(text, code_of(language_of(text)), HEAR_RATE))) as clip:
        return clip.readframes(clip.getnframes())


async def rehearse(address: str, language: str, questions: list[str]) -> None:
    site = urlsplit(address)
    origin = f"{site.scheme}://{site.netloc}"
    spoken = [await question(text) for text in questions]
    async with aiohttp.ClientSession(headers={"Origin": origin}) as session:
        async with session.post(f"{origin}/talk?language={language}") as reply:
            if reply.status != 200:
                raise SystemExit(f"The app wouldn't take the call: {reply.status} {await reply.text()}")
            ticket = await reply.json()
        async with session.ws_connect(f"{origin.replace('http', 'ws', 1)}/browser") as ws:
            await ws.send_json(ticket)
            player = Player(ws)
            jobs = [asyncio.create_task(player.listen()), asyncio.create_task(player.microphone())]
            try:
                await player.quiet(0)
                for text, sound in zip(questions, spoken):
                    if ws.closed:
                        break
                    lines = player.lines
                    player.note(f"ASKED {text}")
                    player.to_say = sound
                    if not await player.quiet(lines) and not ws.closed:
                        player.note("NO REPLY")
                # Hear out an ending that has begun.
                await asyncio.wait(jobs[:1], timeout=120 if player.clues else 5)
            finally:
                for job in jobs:
                    job.cancel()
    player.note(f"Over, with {player.clues} clues")
    path = Path(__file__).parent / "calls" / f"rehearsal-{time.strftime('%Y%m%d-%H%M%S')}.wav"
    path.parent.mkdir(exist_ok=True)
    with wave.open(str(path), "wb") as clip:
        clip.setnchannels(1)
        clip.setsampwidth(2)
        clip.setframerate(SPEAK_RATE)
        clip.writeframes(bytes(player.sound))
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Play the web page's case out loud.")
    parser.add_argument("questions", type=Path, help="a file with one question on each line")
    parser.add_argument("--language", default="en-IN")
    parser.add_argument("--address", default=f"http://127.0.0.1:{config.PORT}")
    args = parser.parse_args()
    config.require("SARVAM_API_KEY")
    lines = [line.strip() for line in args.questions.read_text(encoding="utf-8").splitlines() if line.strip()]
    asyncio.run(rehearse(args.address, args.language, lines))
