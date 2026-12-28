"""Speaks to the page in web/ over a WebSocket: sound as raw 16-bit audio, everything else as JSON."""

import json

from pipecat.frames.frames import (
    AudioRawFrame,
    EndWorkerFrame,
    Frame,
    InputAudioRawFrame,
    InterruptionFrame,
    LLMTextFrame,
    OutputTransportMessageFrame,
    OutputTransportMessageUrgentFrame,
    TTSSpeakFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.serializers.base_serializer import FrameSerializer

import play
from ending import Say
from hosts import Host

HEAR_RATE = 16000
SPEAK_RATE = 24000
# The page sends about 1,300 bytes at a time.
MOST_BYTES = 32000


class BrowserSerializer(FrameSerializer):
    async def serialize(self, frame: Frame) -> list[str | bytes]:
        if isinstance(frame, AudioRawFrame):
            return [frame.audio]
        if isinstance(frame, InterruptionFrame):
            return [json.dumps({"type": "hush"})]
        if isinstance(frame, OutputTransportMessageFrame | OutputTransportMessageUrgentFrame):
            return [] if self.should_ignore_frame(frame) else [json.dumps(frame.message, ensure_ascii=False)]
        return []

    async def deserialize(self, data: str | bytes) -> list[Frame]:
        if not isinstance(data, bytes) or not data or len(data) % 2 or len(data) > MOST_BYTES:
            return []
        return [InputAudioRawFrame(audio=data, sample_rate=HEAR_RATE, num_channels=1)]


class Captions(FrameProcessor):
    """Tells the page who is about to speak, their words, and the clues found so far.

    It sits after the check on each line, so a line that was held back never reaches the page.
    """

    def __init__(self, host: Host):
        super().__init__()
        self._host = host

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMTextFrame | TTSSpeakFrame) and frame.text.strip():
            game = self._host.game
            speaker = game.speaker if game and isinstance(frame, LLMTextFrame) else play.HOST
            if isinstance(frame, Say):
                speaker = frame.who
            message = {
                "type": "line",
                "who": speaker,
                "text": frame.text.strip(),
                "clues": [{"from": clue["held_by"], "fact": game.told(clue)} for clue in (game.found if game else [])],
                "left": game.still_know_something if game else [],
            }
            await self.push_frame(OutputTransportMessageUrgentFrame(message=message))
        elif isinstance(frame, EndWorkerFrame) and direction == FrameDirection.DOWNSTREAM:
            # The goodbye has been said. Our end closes only after Sarvam's have, which can take 10 seconds each.
            await self.push_frame(OutputTransportMessageUrgentFrame(message={"type": "over"}))
        await self.push_frame(frame, direction)
