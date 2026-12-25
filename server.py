"""The web server Twilio talks to.

Twilio asks POST /voice, or another route below, what to do with a call. We answer "stream it to /ws".
Only calls Twilio has signed for can open that stream.
"""

import secrets
import sys
import time

import uvicorn
from fastapi import FastAPI, Request, Response, WebSocket
from loguru import logger
from pipecat.runner.utils import parse_telephony_websocket
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import Connect, VoiceResponse

import cases
import config
import hosts
from call import run_call

PASS_SECONDS = 60

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
# Call SID -> (one-time pass, expiry, who should host the call)
passes: dict[str, tuple[str, float, hosts.Host]] = {}


def issue_pass(call_sid: str, host: hosts.Host) -> str:
    now = time.monotonic()
    for sid in [sid for sid, (_, expiry, _) in passes.items() if expiry < now]:
        del passes[sid]
    token = secrets.token_urlsafe(24)
    passes[call_sid] = (token, now + PASS_SECONDS, host)
    return token


def use_pass(call_sid: str, token: str) -> hosts.Host | None:
    expected, expiry, host = passes.pop(call_sid, ("", 0.0, None))
    if expected and time.monotonic() < expiry and secrets.compare_digest(expected, token):
        return host
    return None


@app.get("/health")
async def health():
    return {"ok": True}


async def call_from_twilio(request: Request) -> str | None:
    """Return the call's SID if Twilio signed this request."""
    form = dict(await request.form())
    # Twilio signs the public https address it called, not our local one.
    url = f"https://{request.headers.get('host', '')}{request.url.path}"
    if request.url.query:
        url += f"?{request.url.query}"
    signature = request.headers.get("x-twilio-signature", "")
    if RequestValidator(config.TWILIO_AUTH_TOKEN).validate(url, form, signature):
        return form["CallSid"]
    logger.warning(f"Refused a {request.url.path} request that Twilio didn't sign")
    return None


def stream_to(request: Request, call_sid: str, host: hosts.Host) -> Response:
    reply = VoiceResponse()
    connect = Connect()
    stream = connect.stream(url=f"wss://{request.headers['host']}/ws")
    stream.parameter(name="pass", value=issue_pass(call_sid, host))
    reply.append(connect)
    return Response(str(reply), media_type="application/xml")


@app.post("/voice")
async def voice(request: Request):
    if not (call_sid := await call_from_twilio(request)):
        return Response(status_code=403)
    return stream_to(request, call_sid, hosts.front_desk())


@app.post("/chat")
async def chat(request: Request):
    if not (call_sid := await call_from_twilio(request)):
        return Response(status_code=403)
    return stream_to(request, call_sid, hosts.chat())


@app.post("/story")
async def story(request: Request, language: str = "en-IN"):
    if not (call_sid := await call_from_twilio(request)):
        return Response(status_code=403)
    if language not in hosts.LINES:
        return Response(status_code=404)
    return stream_to(request, call_sid, hosts.story(language))


@app.post("/approve")
async def approve(request: Request, code: str):
    if not (call_sid := await call_from_twilio(request)):
        return Response(status_code=403)
    try:
        host = hosts.approval(code)
    except KeyError:
        return Response(status_code=404)
    return stream_to(request, call_sid, host)


@app.post("/play")
async def play(request: Request, code: str, language: str = "en-IN"):
    if not (call_sid := await call_from_twilio(request)):
        return Response(status_code=403)
    try:
        host = await hosts.play_case(code, language)
    except KeyError:
        return Response(status_code=404)
    return stream_to(request, call_sid, host)


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    host = None
    try:
        kind, start = await parse_telephony_websocket(websocket)
        if kind == "twilio":
            host = use_pass(start.call_id, start.body.get("pass", ""))
    except Exception as error:
        logger.debug(f"Unreadable stream: {error!r}")
    if not host:
        logger.warning("Refused a stream that didn't come from a signed call")
        await websocket.close(code=1008)
        return

    record = await run_call(websocket, start.stream_id, start.call_id, host)
    if host.makes_case and record.is_open:
        await write_case(record.path)


async def write_case(path) -> None:
    logger.info("Turning the story into a case. This can take a minute or two.")
    try:
        case = cases.load(await cases.make(path))
    except Exception as error:
        logger.error(f"No case yet: {error}. Try again with: python cases.py make calls/{path.name}")
    else:
        logger.info(f"Case ready: {cases.describe(case)}")


if __name__ == "__main__":
    config.require("SARVAM_API_KEY", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN")
    # Pipecat's debug log holds everything a caller says, even before they agree to it being kept.
    logger.remove()
    logger.add(sys.stderr, level=config.LOG_LEVEL)
    uvicorn.run(app, host="127.0.0.1", port=config.PORT)
