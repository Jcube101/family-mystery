"""One phone call: hear the caller, think of a reply, say it."""

import json
import time
from datetime import datetime
from pathlib import Path

from fastapi import WebSocket
from loguru import logger
from pipecat.audio.vad.silero import SileroVADAnalyzer
from pipecat.frames.frames import EndFrame, Frame, TranscriptionFrame, TTSSpeakFrame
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
from pipecat.serializers.twilio import TwilioFrameSerializer
from pipecat.services.sarvam.llm import SarvamLLMService
from pipecat.services.sarvam.stt import SarvamRealtimeSTTService
from pipecat.services.sarvam.tts import SarvamTTSService
from pipecat.transports.websocket.fastapi import (
    FastAPIWebsocketParams,
    FastAPIWebsocketTransport,
)
from pipecat.turns.user_mute import MuteUntilFirstBotCompleteUserMuteStrategy
from pipecat.workers.runner import WorkerRunner

import config
from languages import language_of

GREETING = (
    "Hello! I'm an AI, and I keep a written record of this call. "
    "You can talk to me in English or Tamil. How has your day been?"
)

PROMPT = """You are a warm, curious radio host talking to someone on the phone.
You are an AI, and you say so if asked.

- You can speak English, Tamil, Hindi, Bengali, Telugu, Kannada, Malayalam, Marathi, Gujarati, Punjabi and Odia.
- Reply in the language of the caller's latest message, even if you spoke another one before. If they mix, mix naturally.
- If they ask for a language, or ask whether you speak it, answer in that language and stay in it.
- Write each language in its own script and English words in Latin script. Never romanise.
- Speech-to-text makes mistakes. If one message is suddenly in a language they haven't used and makes little sense, you misheard it: stay in the language you were speaking and ask them to repeat it.
- Say one or two short sentences, then stop or ask one question.
- Your words are spoken aloud, so use no lists, symbols, emoji or stage directions.
- If you didn't catch something, say so and ask again. Don't invent facts about the caller."""

# How long a caller can pause before we take it as the end of their turn.
# Sarvam's default is 1000. Lower is quicker, but cuts off slow speakers.
PAUSE_MS = 700

CALLS_DIR = Path(__file__).parent / "calls"


class CallRecord:
    """Writes the words and delays of a call to calls/, which git ignores."""

    def __init__(self):
        CALLS_DIR.mkdir(exist_ok=True)
        self._path = CALLS_DIR / f"{datetime.now():%Y%m%d-%H%M%S-%f}.jsonl"

    def add(self, **entry) -> None:
        line = json.dumps({"at": round(time.time(), 2), **entry}, ensure_ascii=False)
        with self._path.open("a", encoding="utf-8") as file:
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


class Voice(SarvamTTSService):
    """Sarvam's voice, told which language each sentence is in before saying it."""

    async def run_tts(self, text: str, context_id: str):
        code = self.language_to_service_language(language_of(text))
        if code != self._settings.language:
            await self._update_settings(self.Settings(language=code))
        async for frame in super().run_tts(text, context_id):
            yield frame


def make_ears() -> SarvamRealtimeSTTService:
    return SarvamRealtimeSTTService(
        api_key=config.SARVAM_API_KEY,
        settings=SarvamRealtimeSTTService.Settings(
            model=config.STT_MODEL,
            language=None,  # detect it for each utterance
            mode="codemix",
            stream_type="fast",
            silence_duration_ms=PAUSE_MS,
        ),
    )


def make_brain() -> SarvamLLMService:
    return SarvamLLMService(
        api_key=config.SARVAM_API_KEY,
        settings=SarvamLLMService.Settings(
            model=config.LLM_MODEL,
            system_instruction=PROMPT,
            max_tokens=200,
        ),
    )


def make_voice() -> Voice:
    return Voice(
        api_key=config.SARVAM_API_KEY,
        sample_rate=config.PHONE_RATE,
        settings=Voice.Settings(
            model=config.TTS_MODEL,
            voice=config.TTS_VOICE,
            min_buffer_size=30,  # the lowest Sarvam accepts, for a quicker first sound
        ),
    )


async def run_call(websocket: WebSocket, stream_sid: str, call_sid: str) -> None:
    record = CallRecord()

    transport = FastAPIWebsocketTransport(
        websocket=websocket,
        params=FastAPIWebsocketParams(
            audio_in_enabled=True,
            audio_out_enabled=True,
            session_timeout=int(config.MAX_CALL_MINUTES * 60),
            serializer=TwilioFrameSerializer(
                stream_sid=stream_sid,
                call_sid=call_sid,
                account_sid=config.TWILIO_ACCOUNT_SID,
                auth_token=config.TWILIO_AUTH_TOKEN,
            ),
        ),
    )

    context = LLMContext()
    turns = LLMContextAggregatorPair(
        context,
        user_params=LLMUserAggregatorParams(
            # The caller always hears that this is an AI and that we keep a record.
            user_mute_strategies=[MuteUntilFirstBotCompleteUserMuteStrategy()],
        ),
    )
    delays = UserBotLatencyObserver()

    worker = PipelineWorker(
        Pipeline(
            [
                transport.input(),
                # Only times the delays. Sarvam decides whose turn it is.
                VADProcessor(vad_analyzer=SileroVADAnalyzer()),
                make_ears(),
                Listener(record),
                turns.user(),
                make_brain(),
                make_voice(),
                transport.output(),
                turns.assistant(),
            ]
        ),
        params=PipelineParams(
            audio_in_sample_rate=config.PHONE_RATE,
            audio_out_sample_rate=config.PHONE_RATE,
        ),
        observers=[delays],
        idle_timeout_secs=60,
    )

    @transport.event_handler("on_client_connected")
    async def on_connected(_transport, _client):
        await worker.queue_frame(TTSSpeakFrame(GREETING))

    @transport.event_handler("on_client_disconnected")
    async def on_disconnected(_transport, _client):
        await worker.cancel()

    @transport.event_handler("on_session_timeout")
    async def on_too_long(_transport, _client):
        logger.info("Call reached its time limit")
        await worker.queue_frame(EndFrame())

    @turns.user().event_handler("on_user_turn_stopped")
    async def on_caller_spoke(_aggregator, _strategy, message):
        logger.info(f"Caller: {message.content}")
        record.add(who="caller", text=message.content)

    @turns.assistant().event_handler("on_assistant_turn_stopped")
    async def on_ai_spoke(_aggregator, message):
        logger.info(f"AI: {message.content}")
        record.add(who="ai", text=message.content, interrupted=message.interrupted)

    @delays.event_handler("on_latency_measured")
    async def on_delay(_observer, seconds):
        logger.info(f"Delay: {seconds:.2f}s from the caller's last word to our first sound")
        record.add(delay_seconds=round(seconds, 2))

    runner = WorkerRunner(handle_sigint=False)
    await runner.add_workers(worker)
    await runner.run()
