"""The web server Twilio talks to.

Twilio asks POST /voice what to do with a call. We answer "stream it to /ws".
Only calls Twilio has signed for can open that stream.
"""

import secrets
import time

import uvicorn
from fastapi import FastAPI, Request, Response, WebSocket
from loguru import logger
from pipecat.runner.utils import parse_telephony_websocket
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import Connect, VoiceResponse

import config
from call import run_call

PASS_SECONDS = 60

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
passes: dict[str, tuple[str, float]] = {}  # call SID -> (one-time pass, expiry)


def issue_pass(call_sid: str) -> str:
    now = time.monotonic()
    for sid in [sid for sid, (_, expiry) in passes.items() if expiry < now]:
        del passes[sid]
    token = secrets.token_urlsafe(24)
    passes[call_sid] = (token, now + PASS_SECONDS)
    return token


def use_pass(call_sid: str, token: str) -> bool:
    expected, expiry = passes.pop(call_sid, ("", 0.0))
    return bool(expected) and time.monotonic() < expiry and secrets.compare_digest(expected, token)


@app.get("/health")
async def health():
    return {"ok": True}


@app.post("/voice")
async def voice(request: Request):
    form = dict(await request.form())
    host = request.headers.get("host", "")
    # Twilio signs the public https address it called, not our local one.
    url = f"https://{host}{request.url.path}"
    signature = request.headers.get("x-twilio-signature", "")
    if not RequestValidator(config.TWILIO_AUTH_TOKEN).validate(url, form, signature):
        logger.warning("Refused a /voice request that Twilio didn't sign")
        return Response(status_code=403)

    reply = VoiceResponse()
    connect = Connect()
    stream = connect.stream(url=f"wss://{host}/ws")
    stream.parameter(name="pass", value=issue_pass(form["CallSid"]))
    reply.append(connect)
    return Response(str(reply), media_type="application/xml")


@app.websocket("/ws")
async def ws(websocket: WebSocket):
    await websocket.accept()
    try:
        kind, start = await parse_telephony_websocket(websocket)
        allowed = kind == "twilio" and use_pass(start.call_id, start.body.get("pass", ""))
    except Exception:
        allowed = False
    if not allowed:
        logger.warning("Refused a stream that didn't come from a signed call")
        await websocket.close(code=1008)
        return
    await run_call(websocket, start.stream_id, start.call_id)


if __name__ == "__main__":
    config.require("SARVAM_API_KEY", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN")
    uvicorn.run(app, host="127.0.0.1", port=config.PORT)
