"""The web server Twilio and the web page talk to.

Twilio asks POST /voice, or another route below, what to do with a call. We answer "stream it to /ws".
Only calls Twilio has signed for can open that stream.

The page at / can play one case. It asks POST /talk for a pass, then opens /browser with it.
Nothing starts, by phone or browser, while the lines are closed. See switch.py.
"""

import asyncio
import hashlib
import hmac
import html
import mimetypes
import secrets
import sys
import time
from pathlib import Path
from string import Template
from urllib.parse import urlsplit

import uvicorn
from fastapi import FastAPI, Form, Request, Response, WebSocket
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pipecat.runner.utils import parse_telephony_websocket
from twilio.request_validator import RequestValidator
from twilio.twiml.voice_response import Connect, Hangup, Reject, VoiceResponse

import cases
import config
import home
import hosts
import switch
from call import live, run_browser_call, run_call
from lines import LINES, PERMISSION_LANGUAGES

PASS_SECONDS = 60
WEB = Path(__file__).parent / "web"
SHORTEST_PASSWORD = 12
SIGNED_IN_SECONDS = 60 * 60 * 24 * 30

mimetypes.add_type("application/manifest+json", ".webmanifest")
app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
# Call SID, or a made-up ID for a browser -> (one-time pass, expiry, who should host the call)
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


async def call_from_twilio(request: Request) -> dict | None:
    """Return what Twilio says about the call, if Twilio signed this request."""
    form = dict(await request.form())
    # Twilio signs the public https address it called, not our local one.
    url = f"https://{request.headers.get('host', '')}{request.url.path}"
    if request.url.query:
        url += f"?{request.url.query}"
    signature = request.headers.get("x-twilio-signature", "")
    if RequestValidator(config.TWILIO_AUTH_TOKEN).validate(url, form, signature):
        return form
    logger.warning(f"Refused a {request.url.path} request that Twilio didn't sign")
    return None


def turn_away(form: dict) -> Response:
    """End a call because the lines are closed. Twilio doesn't charge for an incoming call that is rejected."""
    reply = VoiceResponse()
    reply.append(Reject(reason="busy") if form.get("Direction", "inbound") == "inbound" else Hangup())
    return Response(str(reply), media_type="application/xml")


def stream_to(request: Request, call_sid: str, host: hosts.Host) -> Response:
    reply = VoiceResponse()
    connect = Connect()
    stream = connect.stream(url=f"wss://{request.headers['host']}/ws")
    host.address = request.headers["host"]
    stream.parameter(name="pass", value=issue_pass(call_sid, host))
    reply.append(connect)
    return Response(str(reply), media_type="application/xml")


@app.post("/voice")
async def voice(request: Request):
    if not (form := await call_from_twilio(request)):
        return Response(status_code=403)
    if not switch.is_open():
        return turn_away(form)
    return stream_to(request, form["CallSid"], hosts.front_desk())


@app.post("/chat")
async def chat(request: Request):
    if not (form := await call_from_twilio(request)):
        return Response(status_code=403)
    if not switch.is_open():
        return turn_away(form)
    return stream_to(request, form["CallSid"], hosts.chat())


@app.post("/story")
async def story(request: Request, language: str = "en-IN"):
    if not (form := await call_from_twilio(request)):
        return Response(status_code=403)
    if not switch.is_open():
        return turn_away(form)
    if language not in PERMISSION_LANGUAGES:
        return Response(status_code=404)
    return stream_to(request, form["CallSid"], hosts.story(language))


@app.post("/approve")
async def approve(request: Request, code: str):
    if not (form := await call_from_twilio(request)):
        return Response(status_code=403)
    if not switch.is_open():
        return turn_away(form)
    try:
        # We ring storytellers, so theirs is the number called.
        host = hosts.approval(code, form["To"] if form.get("Direction", "").startswith("outbound") else "")
    except KeyError:
        return Response(status_code=404)
    return stream_to(request, form["CallSid"], host)


@app.post("/play")
async def play(request: Request, code: str = "", language: str = "en-IN", step: str = ""):
    if not (form := await call_from_twilio(request)):
        return Response(status_code=403)
    if not switch.is_open():
        return turn_away(form)
    if step:  # a later point in a call home
        reply = home.next_step(step, form, request.headers["host"], language) if language in LINES else None
        return Response(reply, media_type="application/xml") if reply else Response(status_code=404)
    try:
        host = await hosts.play_case(code, language)
    except KeyError:
        return Response(status_code=404)
    return stream_to(request, form["CallSid"], host)


@app.get("/web/said/{language}/{line}.wav")
async def said(language: str, line: str):
    """The fixed words of a call home, for Twilio to play. They name nobody."""
    if language not in LINES or line not in home.LINES:
        return Response(status_code=404)
    try:
        return Response(await home.said(line, language), media_type="audio/wav")
    except Exception as error:
        logger.error(f"Couldn't say {line}: {error!r}")
        return Response(status_code=503)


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
        if switch.is_open():
            await write_case(record.path)
        else:
            logger.warning(f"The lines are closed, so no case yet. Run: python cases.py make calls/{record.path.name}")


async def write_case(path) -> None:
    logger.info("Turning the story into a case. This can take a minute or two.")
    try:
        case = cases.load(await cases.make(path))
    except Exception as error:
        logger.error(f"No case yet: {error}. Try again with: python cases.py make calls/{path.name}")
    else:
        logger.info(f"Case ready: {cases.describe(case)}")


def case_is_ready() -> bool:
    try:
        return cases.load(config.BROWSER_CASE)["status"] == "approved"
    except KeyError:
        return False


@app.get("/lines")
async def lines():
    """What the page may offer right now."""
    is_open = switch.is_open()
    number = config.TWILIO_NUMBER if is_open and config.SHOW_NUMBER else ""
    status = {"open": is_open, "browser": is_open and case_is_ready(), "number": number, "languages": list(LINES)}
    return JSONResponse(status, headers={"Cache-Control": "no-store"})


browser_calls = 0


def from_our_page(headers) -> bool:
    return bool(headers.get("host")) and urlsplit(headers.get("origin", "")).netloc == headers["host"]


@app.post("/talk")
async def talk(request: Request, language: str = "en-IN"):
    """Give the page a pass for one call."""
    if not from_our_page(request.headers) or language not in LINES:
        return Response(status_code=403)
    if not switch.is_open() or not case_is_ready():
        return JSONResponse({"problem": "closed"}, status_code=503)
    if browser_calls >= config.MAX_BROWSER_CALLS:
        return JSONResponse({"problem": "busy"}, status_code=503)
    try:
        host = await hosts.play_case(config.BROWSER_CASE, language, told=True)
    except Exception as error:
        logger.error(f"Couldn't set the scene for a browser call: {error!r}")
        return JSONResponse({"problem": "broken"}, status_code=503)
    call_id = f"browser-{secrets.token_urlsafe(12)}"
    return {"call": call_id, "pass": issue_pass(call_id, host)}


@app.websocket("/browser")
async def browser(websocket: WebSocket):
    global browser_calls
    if not from_our_page(websocket.headers):
        await websocket.close(code=1008)
        return
    await websocket.accept()
    host = None
    try:
        hello = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        host = use_pass(str(hello["call"]), str(hello["pass"]))
    except Exception as error:
        logger.debug(f"Unreadable browser call: {error!r}")
    if not host or not switch.is_open() or browser_calls >= config.MAX_BROWSER_CALLS:
        await websocket.close(code=1008)
        return
    browser_calls += 1
    try:
        await run_browser_call(websocket, host)
    finally:
        browser_calls -= 1


def signed_in_cookie() -> str:
    """Proof of knowing the password. Changing the password signs everyone out."""
    return hmac.new(config.SWITCH_PASSWORD.encode(), b"family-mystery switch", hashlib.sha256).hexdigest()


def is_signed_in(request: Request) -> bool:
    return hmac.compare_digest(request.cookies.get("switch", "").encode(), signed_in_cookie().encode())


def page_files() -> str:
    """Where the page's files are, under a name that changes when any of them does.

    Cloudflare tells browsers to keep files for hours, so a fix would otherwise take that long to show.
    """
    changes = sorted((path.name, path.stat().st_mtime_ns) for path in WEB.iterdir() if path.is_file())
    return f"/web/v-{hashlib.sha256(repr(changes).encode()).hexdigest()[:10]}"


class PageFiles(StaticFiles):
    def get_path(self, scope) -> str:
        first, _, rest = super().get_path(scope).replace("\\", "/").partition("/")
        return rest if first.startswith("v-") and rest else super().get_path(scope)


def switch_page(name: str, status: int = 200, **words) -> Response:
    page = Template((WEB / name).read_text(encoding="utf-8")).substitute(words, web=page_files())
    return HTMLResponse(page, status, headers={"Cache-Control": "no-store"})


@app.get("/switch")
async def see_switch(request: Request):
    if len(config.SWITCH_PASSWORD) < SHORTEST_PASSWORD:
        return Response(status_code=404)
    if not is_signed_in(request):
        return switch_page("switch-sign-in.html", problem="")
    is_open = switch.is_open()
    count = len(live)
    calls = f"{count} {'call' if count == 1 else 'calls'} in progress"
    return switch_page(
        "switch.html",
        state="open" if is_open else "closed",
        heading="Lines open" if is_open else "Lines closed",
        detail=f"{calls}. Phone and browser calls are being answered."
        if is_open
        else "Phone calls get a busy tone. The web page stays up and says the lines are closed.",
        to="off" if is_open else "on",
        button="Close the lines" if is_open else "Open the lines",
        warning="This cuts off any call in progress." if is_open and count else "",
    )


@app.post("/switch")
async def use_switch(request: Request, password: str = Form(""), to: str = Form("")):
    if len(config.SWITCH_PASSWORD) < SHORTEST_PASSWORD:
        return Response(status_code=404)
    if not from_our_page(request.headers):
        return Response(status_code=403)
    reply = RedirectResponse("/switch", status_code=303)
    if password:
        if not hmac.compare_digest(password.encode(), config.SWITCH_PASSWORD.encode()):
            await asyncio.sleep(1)
            return switch_page("switch-sign-in.html", 403, problem="That isn't the password. Try again.")
        reply.set_cookie(
            "switch",
            signed_in_cookie(),
            max_age=SIGNED_IN_SECONDS,
            path="/switch",
            secure=True,
            httponly=True,
            samesite="strict",
        )
    elif not is_signed_in(request):
        return switch_page("switch-sign-in.html", 403, problem="Please sign in again.")
    elif to in ("on", "off"):
        switch.turn(to == "on")
        logger.info(f"The lines were switched {to}")
    return reply


@app.middleware("http")
async def page_headers(request: Request, call_next):
    reply = await call_next(request)
    reply.headers["X-Content-Type-Options"] = "nosniff"
    reply.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    reply.headers["Content-Security-Policy"] = (
        "default-src 'self'; img-src 'self' data:; connect-src 'self' wss:; "
        "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'"
    )
    if request.url.path.startswith("/web/"):
        # These never change under one name. Anything else is checked for a new version each time.
        fixed = request.url.path.startswith(("/web/fonts/", "/web/vendor/", "/web/v-"))
        reply.headers["Cache-Control"] = "public, max-age=2592000" if fixed else "no-cache"
        if request.url.path.endswith("/service-worker.js"):
            # It sits in /web/ with the other files, but looks after the page at /.
            reply.headers["Service-Worker-Allowed"] = "/"
    return reply


@app.api_route("/", methods=["GET", "HEAD"])
async def front_page(request: Request):
    # A shared link needs the picture's full address.
    words = {"base": html.escape(str(request.base_url)[:-1]), "web": page_files()}
    page = Template((WEB / "index.html").read_text(encoding="utf-8"))
    return HTMLResponse(page.substitute(words), headers={"Cache-Control": "no-cache"})


app.mount("/web", PageFiles(directory=WEB))


if __name__ == "__main__":
    config.require("SARVAM_API_KEY", "TWILIO_ACCOUNT_SID", "TWILIO_AUTH_TOKEN")
    # Pipecat's debug log holds everything a caller says, even before they agree to it being kept.
    logger.remove()
    logger.add(sys.stderr, level=config.LOG_LEVEL)
    if not switch.is_open():
        logger.warning("The lines are closed, so no call will be answered. To open them: python switch.py on")
    uvicorn.run(app, host="127.0.0.1", port=config.PORT)
