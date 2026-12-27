"""How a game finishes: every clue found, or out of time. Also the host's tips along the way.

One line follows another only when the voice falls silent, because each may be in a different voice.
"""

import asyncio
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from loguru import logger
from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    BotStoppedSpeakingFrame,
    EndWorkerFrame,
    Frame,
    LLMContextFrame,
    TTSSpeakFrame,
    UserStartedSpeakingFrame,
    UserStoppedSpeakingFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.turns.user_mute import BaseUserMuteStrategy

import cases
import config
import hosts
import play
import yes
from hosts import Host, Spoken

# How long to wait for the player's guess, or for their answer, before carrying on without it.
GUESS_SECONDS = 12
# A guess has pauses in it, so wait this long after one before taking it as finished.
GUESS_PAUSE = 2.5


@dataclass
class Say(TTSSpeakFrame):
    """A fixed line in someone's voice."""

    who: str = play.HOST
    clip: Path | None = None

    @property
    def voice(self) -> str:
        return config.TTS_VOICE if self.who == play.HOST else config.STORYTELLER_VOICE


class Ending(FrameProcessor):
    """Sits before the AI, and takes over from it once every clue is found."""

    def __init__(self, host: Host):
        super().__init__()
        self._host = host
        self._state = "playing"  # then "announcing", "guessing", "offering", "deciding" and "closing"
        self._ring_home = False  # once we have finished talking
        self._lines: deque[Spoken] = deque()
        self._talking = False  # whether any of our voices is
        self._clock: asyncio.Task | None = None

    @property
    def muted(self) -> bool:
        """The player can't cut off the last clue or anything after it, except to offer their guess."""
        won = bool(self._host.game and self._host.game.won)
        return self._state in ("announcing", "offering", "closing") or (won and self._state == "playing")

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, BotStartedSpeakingFrame):
            self._talking = True
            await self._stop_clock()
        elif isinstance(frame, UserStartedSpeakingFrame):
            await self._stop_clock()
            if self._host.game:
                self._host.game.tip = None  # they have thought of something to ask
        elif isinstance(frame, UserStoppedSpeakingFrame) and self._state in ("guessing", "deciding"):
            await self._start_clock()
        elif isinstance(frame, LLMContextFrame) and self._state != "playing":
            if self._state == "guessing":
                await self._start_clock(GUESS_PAUSE)
            elif self._state == "deciding":
                await self._decide(yes.latest_words(frame.context.get_messages()))
            return
        await self.push_frame(frame, direction)
        if isinstance(frame, BotStoppedSpeakingFrame):
            self._talking = False
            await self._after_silence()

    async def _after_silence(self):
        """Somebody has just finished talking."""
        game = self._host.game
        if self._state == "playing" and game and game.won:
            self._state = "announcing"
            await self._say(hosts.won(game))
        elif self._state == "playing" and game and game.tip:
            tip = await hosts.tip(game, game.tip)
            # They may have spoken while it was being translated.
            if tip and game.tip and self._state == "playing":
                game.tip = None
                await self._say(Spoken(tip))
        elif self._state == "announcing":
            self._state = "guessing"
            await self._start_clock()
        elif self._state == "offering":
            self._state = "deciding"
            await self._start_clock()
        elif self._state == "closing":
            if self._lines:
                await self._say(self._lines.popleft())
            elif self._ring_home:
                self._ring_home = False
                try:
                    await self._host.ring_home()
                except Exception as error:
                    logger.error(f"Couldn't ring the storyteller: {error!r}")
                    await self._close(hosts.farewell(game))
            else:
                await self.push_frame(EndWorkerFrame())

    async def _say(self, line: Spoken):
        await self.push_frame(Say(line.text, who=line.who, clip=line.clip))

    async def _after_guess(self):
        """Tell the ending of a made-up case, or offer to ring a real storyteller who has agreed to it."""
        game = self._host.game
        code = game.case["code"]
        if self._host.ring_home and cases.storyteller_phone(code) and not cases.stand_in(code, game.language):
            self._state = "offering"
            await self._stop_clock()
            await self._say(hosts.offer_to_ring(game))
        else:
            await self._close(hosts.farewell(game))

    async def _decide(self, answer: str):
        self._state = "closing"
        game = self._host.game
        # Anything but a clear yes, and nobody's phone rings.
        if await yes.verdict("Shall I ring the storyteller for you now?", answer) == "yes":
            self._ring_home = True
            await self._close([hosts.ringing(game)])
        else:
            await self._close(hosts.farewell(game))

    async def _close(self, lines: list[Spoken]):
        self._state = "closing"
        await self._stop_clock()
        self._lines.extend(lines)
        if not self._talking:
            await self._say(self._lines.popleft())

    async def time_up(self, gone_quiet: bool = False) -> None:
        """Say goodbye properly, when the call has run too long or the player has stopped talking. A player who has every clue is left to finish."""
        game = self._host.game
        if not game:
            await self.push_frame(EndWorkerFrame())
        elif self._state == "playing" and not game.won:
            logger.info("Nobody is talking" if gone_quiet else "Out of time")
            await self._close([hosts.time_up(game, gone_quiet)])

    async def _start_clock(self, seconds: float | None = None):
        await self._stop_clock()
        self._clock = self.create_task(self._wait_for_guess(seconds or GUESS_SECONDS))

    async def _stop_clock(self):
        clock, self._clock = self._clock, None
        if clock and clock is not asyncio.current_task():
            await self.cancel_task(clock)

    async def _wait_for_guess(self, seconds: float):
        await asyncio.sleep(seconds)
        self._clock = None
        if self._state == "guessing":
            await self._after_guess()
        elif self._state == "deciding":
            await self._close(hosts.farewell(self._host.game))

    async def cleanup(self):
        await self._stop_clock()
        await super().cleanup()


class MuteAtTheEnd(BaseUserMuteStrategy):
    def __init__(self, ending: Ending):
        super().__init__()
        self._ending = ending

    async def process_frame(self, frame: Frame) -> bool:
        return self._ending.muted
