"""One call, by phone or browser: hear the caller, think of a reply, say it."""

import asyncio
import json
import time
import wave
from datetime import datetime
from pathlib import Path

from fastapi import WebSocket
from loguru import logger
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import (
    EndFrame,
    EndWorkerFrame,
    Frame,
    InputDTMFFrame,
    InterimTranscriptionFrame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    OutputTransportMessageUrgentFrame,
    ProposedUserStartedSpeakingFrame,
    ProposedUserStoppedSpeakingFrame,
    TranscriptionFrame,
    TTSAudioRawFrame,
    TTSSpeakFrame,
)
from pipecat.observers.user_bot_latency_observer import UserBotLatencyObserver
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import (
    LLMContextAggregatorPair,
    LLMUserAggregatorParams,
)
from pipecat.processors.audio.vad_processor import VADProcessor
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.serializers.base_serializer import FrameSerializer
from pipecat.serializers.twilio import TwilioFrameSerializer
from pipecat.services.sarvam.llm import SarvamLLMService
from pipecat.services.sarvam.stt import SarvamRealtimeSTTService
from pipecat.services.sarvam.tts import SarvamTTSService
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketParams,
    FastAPIWebsocketTransport,
)
from pipecat.turns.user_mute import BaseUserMuteStrategy, MuteUntilFirstBotCompleteUserMuteStrategy
from pipecat.workers.runner import WorkerRunner

import cases
import config
import home
import hosts
import lines
import play
import sarvam
import switch
import yes
from browser import HEAR_RATE, SPEAK_RATE, BrowserSerializer, Captions
from digits import digits_in
from ending import Ending, MuteAtTheEnd, Say
from hosts import Host, Permission
from languages import code_of, language_of, with_language_note

TwilioOptions = TwilioFrameSerializer.InputParams

# How many times to ask before taking silence or confusion as a no.
TRIES = 3

# A game that has run out of time gets this long to finish what it is saying.
LAST_WORDS_SECONDS = 180

# How long nobody may talk before the call ends.
QUIET_SECONDS = 60

CALLS_DIR = Path(__file__).parent / "calls"

# How often a call checks that the lines are still open.
SWITCH_SECONDS = 2

# The calls going on now.
live: set[PipelineWorker] = set()


NAME_PAUSE = 0.5  # how long someone gets to go on after saying only a name


class CallRecord:
    """Writes the words and delays of a call to calls/, which git ignores.

    With `hold`, nothing reaches the disk until open() is called.
    """

    def __init__(self, hold: bool = False):
        self.path = CALLS_DIR / f"{datetime.now():%Y%m%d-%H%M%S-%f}.jsonl"
        self._held: list[str] | None = [] if hold else None

    @property
    def is_open(self) -> bool:
        return self._held is None

    def open(self) -> None:
        held, self._held = self._held or [], None
        for line in held:
            self._write(line)

    def discard(self) -> None:
        if self._held is not None:
            self._held = []

    def add(self, **entry) -> None:
        line = json.dumps({"at": round(time.time(), 2), **entry}, ensure_ascii=False)
        if self._held is None:
            self._write(line)
        else:
            self._held.append(line)

    def _write(self, line: str) -> None:
        CALLS_DIR.mkdir(exist_ok=True)
        with self.path.open("a", encoding="utf-8") as file:
            file.write(line + "\n")


class Listener(FrameProcessor):
    """Notes which language Sarvam detected and how sure it was, to trace mishearings."""

    def __init__(self, record: CallRecord):
        super().__init__()
        self._record = record

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, TranscriptionFrame):
            details = frame.result or {}
            self._record.add(
                heard=frame.text,
                language=details.get("language"),
                language_confidence=details.get("language_confidence"),
            )
        await self.push_frame(frame, direction)


class Murmurs(FrameProcessor):
    """Keeps breaths and murmurs out of a game.

    Sarvam reports speech before it has any words. Taken at once, a breath cut the characters off, and was then
    answered as if it were a question. So a turn begins only once there is a word in it.
    """

    def __init__(self, host: Host):
        super().__init__()
        self._host = host
        self._start: Frame | None = None  # a turn that has no words yet
        self._stop: Frame | None = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if not self._host.game or direction != FrameDirection.DOWNSTREAM:
            pass
        elif isinstance(frame, ProposedUserStartedSpeakingFrame):
            self._start, self._stop = frame, None
            return
        elif isinstance(frame, ProposedUserStoppedSpeakingFrame) and self._start:
            self._stop = frame
            return
        elif isinstance(frame, TranscriptionFrame | InterimTranscriptionFrame):
            if self._host.game.is_noise(frame.text, finished=isinstance(frame, TranscriptionFrame)):
                if self._start:
                    return
            elif self._start:
                await self.push_frame(self._start)
                await self.push_frame(frame)
                if self._stop:
                    await self.push_frame(self._stop)
                self._start = self._stop = None
                return
        await self.push_frame(frame, direction)


class Gate(FrameProcessor):
    """Stands between the caller and the AI until permission is given.

    Prism judges each answer. Anything but a clear yes keeps the gate shut, and
    that includes Prism being slow or unavailable.
    """

    def __init__(self, permission: Permission, record: CallRecord):
        super().__init__()
        self._permission = permission
        self._record = record
        self._tries = 0
        self._state = "asking"

    @property
    def closed(self) -> bool:
        return self._state == "closed"

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if not isinstance(frame, LLMContextFrame) or self._state == "open":
            await self.push_frame(frame, direction)
        elif self._state == "asking":
            await self._judge(frame)

    async def _judge(self, frame: LLMContextFrame):
        answer = yes.latest_words(frame.context.get_messages())
        verdict = await yes.verdict(self._permission.meaning, answer)

        self._tries += 1
        if verdict == "yes":
            self._permission.on_yes()
            self._record.open()
            if self._permission.then:
                self._permission, self._tries = self._permission.then, 0
                await self.push_frame(TTSSpeakFrame(self._permission.ask))
            elif self._permission.yes:
                await self._say_goodbye(self._permission.yes)
            else:
                self._state = "open"
                await self.push_frame(frame)
        elif verdict == "no" or self._tries >= TRIES:
            self._record.discard()
            await self._say_goodbye(self._permission.no)
        else:
            await self.push_frame(TTSSpeakFrame(self._permission.again))

    async def _say_goodbye(self, line: str):
        self._state = "closed"
        await self.push_frame(TTSSpeakFrame(line))
        await self.push_frame(EndWorkerFrame())  # hangs up once the line has been said


class CodeDesk(FrameProcessor):
    """Stands between the caller and the AI until they give the code of a case, by voice or keypad."""

    def __init__(self, host: Host):
        super().__init__()
        self._host = host
        self._said = self._pressed = ""
        self._tries = 0
        self._state = "asking"

    @property
    def closed(self) -> bool:
        return self._state == "closed"

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if self._state == "open":
            await self.push_frame(frame, direction)
        elif isinstance(frame, InputDTMFFrame):
            if self._state == "asking" and frame.button.value.isdigit():
                self._pressed += frame.button.value
                if len(self._pressed) == 4:
                    code, self._pressed = self._pressed, ""
                    await self._try(code, "en-IN")
        elif not isinstance(frame, LLMContextFrame):
            await self.push_frame(frame, direction)
        elif self._state == "asking":
            await self._listen(frame.context.get_messages()[-1]["content"])

    async def _listen(self, text: str):
        language = code_of(language_of(text))
        digits = digits_in(text)
        # People pause between digits, so one code can take several turns.
        self._said = digits if len(digits) >= 4 else self._said + digits
        if len(self._said) == 4:
            code, self._said = self._said, ""
            await self._try(code, language)
        elif digits and len(self._said) < 4:
            await self._say("code_more", language)
        else:
            self._said = ""
            await self._miss("code_again", language)

    async def _try(self, code: str, language: str):
        self._state = "looking"
        try:
            if cases.load(code)["status"] != "approved":
                raise KeyError(code)
            await self._say("code_found", language)
            self._host.game, scene = await play.begin(code, language, hosts.SPEAKING)
        except KeyError:
            self._state = "asking"
            await self._miss("code_unknown", language)
        except Exception as error:
            logger.error(f"Couldn't open case {code}: {error!r}")
            self._state = "asking"
            await self._miss("code_unknown", language)
        else:
            self._state = "open"
            await self.push_frame(TTSSpeakFrame(scene))

    async def _miss(self, line: str, language: str):
        self._tries += 1
        if self._tries < TRIES:
            await self._say(line, language)
        else:
            self._state = "closed"
            await self._say("code_bye", language)
            await self.push_frame(EndWorkerFrame())

    async def _say(self, line: str, language: str):
        await self.push_frame(TTSSpeakFrame(lines.line(language, line)))


class MuteOnceClosed(BaseUserMuteStrategy):
    """Stops the caller talking over the goodbye, which would lose it."""

    def __init__(self, gate: Gate | CodeDesk):
        super().__init__()
        self._gate = gate

    async def process_frame(self, frame: Frame) -> bool:
        return self._gate.closed


def read_clip(path: Path) -> tuple[bytes, int]:
    with wave.open(str(path)) as clip:
        if clip.getnchannels() != 1 or clip.getsampwidth() != 2:
            raise ValueError("it must be 16-bit mono")
        return clip.readframes(clip.getnframes()), clip.getframerate()


class Voice(SarvamTTSService):
    """Sarvam's voice, told which language each sentence is in before saying it."""

    speaker = config.TTS_VOICE  # whoever is talking now
    clip: Path | None = None  # a recording to play in place of the next line

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        if isinstance(frame, Say):
            self.speaker, self.clip = frame.voice, frame.clip
        await super().process_frame(frame, direction)

    async def run_tts(self, text: str, context_id: str):
        clip, self.clip = self.clip, None
        if clip:
            try:
                sound, rate = read_clip(clip)
            except Exception as error:
                logger.error(f"Couldn't read {clip.name}, so using the live voice: {error!r}")
            else:
                for start in range(0, len(sound), rate // 5 * 2):  # 200 ms at a time
                    yield TTSAudioRawFrame(sound[start : start + rate // 5 * 2], rate, 1, context_id=context_id)
                return
        code = self.language_to_service_language(language_of(text))
        if (code, self.speaker) != (self._settings.language, self._settings.voice):
            await self._update_settings(self.Settings(language=code, voice=self.speaker))
        async for frame in super().run_tts(text, context_id):
            yield frame


class Prompter(FrameProcessor):
    """Hands the AI its part for each reply: who it is, what it knows and which language to use."""

    def __init__(self, host: Host, voice: Voice, record: CallRecord):
        super().__init__()
        self._host, self._voice, self._record = host, voice, record

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame):
            messages = frame.context.get_messages()
            if game := self._host.game:
                if game.only_a_name(messages[-1]["content"]):
                    # The question often follows the name after a breath, and cancels this. Saying hello at once talked over it.
                    await asyncio.sleep(NAME_PAUSE)
                messages = await game.next_line(messages)
                self._voice.speaker = game.voice
                self._record.add(answering=game.speaker, clues_opened=len(game.found))
                if game.script:
                    # Already written, so there is no model to wait for.
                    for said in (LLMFullResponseStartFrame(), LLMTextFrame(game.script), LLMFullResponseEndFrame()):
                        await self.push_frame(said)
                    return
            else:
                messages = [
                    {"role": "system", "content": self._host.prompt},
                    *with_language_note(messages),
                ]
            frame = LLMContextFrame(LLMContext(messages))
        await self.push_frame(frame, direction)


class Censor(FrameProcessor):
    """Holds each reply until it has been checked against the sealed ending."""

    def __init__(self, host: Host):
        super().__init__()
        self._host = host
        self._line = ""

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if not self._host.game:
            pass
        elif isinstance(frame, LLMTextFrame):
            self._line += frame.text
            return
        elif isinstance(frame, LLMFullResponseStartFrame):
            self._line = ""
        elif isinstance(frame, LLMFullResponseEndFrame) and self._line.strip():
            await self.push_frame(LLMTextFrame(await self._host.game.safe(self._line)))
        await self.push_frame(frame, direction)


def make_ears(pause_ms: int) -> SarvamRealtimeSTTService:
    return SarvamRealtimeSTTService(
        api_key=config.SARVAM_API_KEY,
        settings=SarvamRealtimeSTTService.Settings(
            model=config.STT_MODEL,
            language=None,  # detect it for each utterance
            mode="codemix",
            stream_type="fast",
            silence_duration_ms=pause_ms,
            # No keyterms: given the characters' names, Sarvam wrote them down for breaths and murmurs.
        ),
    )


def make_brain() -> SarvamLLMService:
    return SarvamLLMService(
        api_key=config.SARVAM_API_KEY,
        settings=SarvamLLMService.Settings(
            model=config.LLM_MODEL,
            max_tokens=200,
            frequency_penalty=config.VARIETY,
        ),
    )


def make_voice(rate: int) -> Voice:
    return Voice(
        api_key=config.SARVAM_API_KEY,
        sample_rate=rate,
        settings=Voice.Settings(
            model=config.TTS_MODEL,
            voice=config.TTS_VOICE,
            min_buffer_size=30,  # the lowest Sarvam accepts, for a quicker first sound
        ),
    )


async def run_call(websocket: WebSocket, stream_sid: str, call_sid: str, host: Host) -> CallRecord:
    """Hold one phone call, and return its record."""
    hang_up = TwilioOptions()
    serializer = TwilioFrameSerializer(
        stream_sid=stream_sid,
        call_sid=call_sid,
        account_sid=config.TWILIO_ACCOUNT_SID,
        auth_token=config.TWILIO_AUTH_TOKEN,
        params=hang_up,
    )

    async def ring_home() -> None:
        game = host.game
        # Our end of the call is about to close, and that mustn't hang up on the player.
        hang_up.auto_hang_up = False
        try:
            await home.connect(call_sid, host.address, game.case["code"], hosts.spoken_language(game))
        except Exception:
            hang_up.auto_hang_up = True
            raise

    host.ring_home = ring_home
    return await converse(websocket, serializer, host, config.PHONE_RATE, config.PHONE_RATE)


async def run_browser_call(websocket: WebSocket, host: Host) -> CallRecord:
    """Hold one call from the web page, and return its record."""
    return await converse(websocket, BrowserSerializer(), host, HEAR_RATE, SPEAK_RATE, captions=True)


async def converse(
    websocket: WebSocket,
    serializer: FrameSerializer,
    host: Host,
    hear_rate: int,
    speak_rate: int,
    captions: bool = False,
) -> CallRecord:
    record = CallRecord(hold=host.save_after_yes)
    # The caller always hears that this is an AI and that we keep a record.
    ending = Ending(host)
    mutes = [MuteUntilFirstBotCompleteUserMuteStrategy(), MuteAtTheEnd(ending)]
    gates = []
    if host.permission or host.asks_code:
        gate = Gate(host.permission, record) if host.permission else CodeDesk(host)
        gates.append(gate)
        mutes.append(MuteOnceClosed(gate))

    seconds = (host.minutes or config.MAX_CALL_MINUTES) * 60
    is_game = bool(host.game or host.asks_code)
    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            session_timeout=int(seconds + (LAST_WORDS_SECONDS if is_game else 0)),
            serializer=serializer,
        ),
    )

    context = LLMContext()
    turns = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            user_mute_strategies=mutes,
        ),
    )
    delays = UserBotLatencyObserver()
    voice = make_voice(speak_rate)

    worker = PipelineWorker(
        Pipeline(
            [
                transport.input(),
                # Only times the delays. Sarvam decides whose turn it is.
                VADProcessor(vad_analyzer=SileroVADAnalyzer()),
                make_ears(host.pause_ms),
                Listener(record),
                Murmurs(host),
                turns.user(),
                *gates,
                ending,
                Prompter(host, voice, record),
                make_brain(),
                Censor(host),
                *([Captions(host)] if captions else []),
                voice,
                transport.output(),
                turns.assistant(),
            ]
        ),
        params=PipelineParams(
            audio_in_sample_rate=hear_rate,
            audio_out_sample_rate=speak_rate,
        ),
        observers=[delays],
        idle_timeout_secs=QUIET_SECONDS,
        cancel_on_idle_timeout=not is_game,  # a game says goodbye first
    )

    said_goodbye = False

    @worker.event_handler("on_idle_timeout")
    async def on_quiet(_worker):
        nonlocal said_goodbye
        if is_game and said_goodbye:
            await worker.cancel()
        elif is_game:
            said_goodbye = True
            await ending.time_up(gone_quiet=True)

    @transport.event_handler("on_client_connected")
    async def on_connected(_transport, _client):
        await worker.queue_frame(TTSSpeakFrame(host.greeting))

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(_transport, _client):
        await worker.cancel()

    @transport.event_handler("on_session_timeout")
    async def on_too_long(_transport, _client):
        logger.info("Call reached its time limit")
        await worker.queue_frame(EndFrame())

    @turns.user().event_handler("on_user_turn_stopped")
    async def on_caller_spoke(_aggregator, _strategy, message):
        if record.is_open:
            logger.debug(f"Caller: {message.content}")
        record.add(who="caller", text=message.content)
        if captions:
            heard = {"type": "heard", "text": message.content}
            await worker.queue_frame(OutputTransportMessageUrgentFrame(message=heard))

    @turns.assistant().event_handler("on_assistant_turn_stopped")
    async def on_ai_spoke(_aggregator, message):
        logger.debug(f"AI: {message.content}")
        record.add(who="ai", text=message.content, interrupted=message.interrupted)

    @delays.event_handler("on_latency_measured")
    async def on_delay(_observer, seconds):
        logger.info(f"Delay: {seconds:.2f}s from the caller's last word to our first sound")
        record.add(delay_seconds=round(seconds, 2))

    async def end_if_switched_off():
        while switch.is_open():
            await asyncio.sleep(SWITCH_SECONDS)
        logger.info("The lines were closed, so this call ends")
        await worker.cancel()

    async def end_when_time_is_up():
        await asyncio.sleep(seconds)
        await ending.time_up()

    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    watches = [asyncio.create_task(end_if_switched_off())]
    if is_game:
        watches.append(asyncio.create_task(end_when_time_is_up()))
    live.add(worker)
    try:
        await runner.run()
    finally:
        live.discard(worker)
        for watch in watches:
            watch.cancel()
    return record
