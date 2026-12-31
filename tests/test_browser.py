"""The web page's way in, and the switch that closes every line."""

import asyncio
import json
import math
import re
from pathlib import Path

import aiohttp
import pytest
import websockets
from fastapi.testclient import TestClient
from test_call import FakeServices, add_example, nobody_new, post_voice, serve, signed, until, use_stand_ins, with_call
from test_call import settings  # noqa: F401  (a fixture)

import call
import cases
import config
import lines
import phone
import play
import server
import switch

WEB = Path(server.__file__).parent / "web"

PASSWORD = "a long enough password"
LOUD = b"".join(int(12000 * math.sin(i / 8)).to_bytes(2, "little", signed=True) for i in range(640))


class Page:
    """The browser's end of a call."""

    def __init__(self, ws):
        self.ws, self.audio, self.messages, self.talking = ws, 0, [], False

    async def microphone(self):
        while True:
            await self.ws.send(LOUD if self.talking else bytes(1280))  # 40 ms
            await asyncio.sleep(0.04)

    async def ear(self):
        async for data in self.ws:
            if isinstance(data, bytes):
                self.audio += 1
            else:
                self.messages.append(json.loads(data))


async def with_browser_call(monkeypatch, services, conversation):
    fake, fake_task, fake_port = await serve(services.app)
    ours, our_task, port = await serve(server.app)
    use_stand_ins(monkeypatch, fake_port)
    origin = f"http://127.0.0.1:{port}"
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(f"{origin}/talk", headers={"Origin": origin}) as reply:
                assert reply.status == 200
                ticket = await reply.json()
        async with websockets.connect(f"ws://127.0.0.1:{port}/browser", origin=origin) as ws:
            await ws.send(json.dumps(ticket))
            page = Page(ws)
            jobs = [asyncio.create_task(page.ear()), asyncio.create_task(page.microphone())]
            try:
                await conversation(page)
            finally:
                for job in jobs:
                    job.cancel()
    finally:
        fake.should_exit = ours.should_exit = True
        await asyncio.gather(fake_task, our_task)


def browser_services(**changes):
    services = FakeServices(
        heard=[("Murugan, hello there.", "en-IN")], replies=["Hello to you."], decisions=nobody_new, **changes
    )
    services.speak_rate = "24000"
    services.pause_bytes = 3200
    return services


def test_a_call_from_the_page(monkeypatch):
    add_example()
    services = browser_services(tts_chunks=5)

    async def conversation(page):
        await until(lambda: page.audio >= 5, "the opening")
        await asyncio.sleep(1.5)
        page.talking = True
        await asyncio.sleep(0.4)
        page.talking = False
        await until(lambda: any(m.get("who") == "Murugan" for m in page.messages), "a character's line")
        before = page.audio
        await until(lambda: page.audio > before, "their voice")

    asyncio.run(with_browser_call(monkeypatch, services, conversation))
    assert services.stt_query["sample_rate"] == "16000"


def test_what_the_page_is_told(monkeypatch):
    add_example()
    services = browser_services(tts_chunks=5)
    seen = []

    async def conversation(page):
        await until(lambda: page.audio >= 5, "the opening")
        await asyncio.sleep(1.5)
        page.talking = True
        await asyncio.sleep(0.4)
        page.talking = False
        await until(lambda: any(m.get("who") == "Murugan" for m in page.messages), "a character's line")
        seen.extend(page.messages)

    asyncio.run(with_browser_call(monkeypatch, services, conversation))
    first = next(m for m in seen if m["type"] == "line")
    assert first["who"] == "host" and "AI" not in first["text"] and "Tiffin" in first["text"]
    assert {"type": "heard", "text": "Murugan, hello there."} in seen
    assert {"type": "line", "who": "Murugan", "text": "Hello to you.", "clues": [], "left": play.Game(cases.load("1210"), {"voices": {}}, "").names} in seen


def test_the_page_hears_that_the_call_is_over_without_waiting_for_sarvam(monkeypatch):
    add_example()
    monkeypatch.setattr(call, "QUIET_SECONDS", 2)
    slow = call.SarvamTTSService._disconnect_websocket

    async def slowly(service):
        await asyncio.sleep(3)
        await slow(service)

    monkeypatch.setattr(call.SarvamTTSService, "_disconnect_websocket", slowly)

    async def conversation(page):
        await until(lambda: {"type": "over"} in page.messages, "word that it's over")
        assert "gone quiet" in page.messages[-2]["text"] and page.messages.count({"type": "over"}) == 1
        assert page.ws.close_code is None

    asyncio.run(with_browser_call(monkeypatch, browser_services(), conversation))


def test_closing_the_lines_ends_a_browser_call(monkeypatch):
    add_example()
    monkeypatch.setattr(call, "SWITCH_SECONDS", 0.1)

    async def conversation(page):
        await until(lambda: page.audio >= 2, "the opening")
        assert len(call.live) == 1
        switch.turn(False)
        await asyncio.wait_for(page.ws.wait_closed(), 5)
        await until(lambda: not call.live, "the call to be forgotten")

    asyncio.run(with_browser_call(monkeypatch, browser_services(), conversation))


def test_closing_the_lines_hangs_up_the_phone(monkeypatch):
    monkeypatch.setattr(call, "SWITCH_SECONDS", 0.1)
    services = FakeServices(heard=[], replies=[])

    async def conversation(caller):
        await until(lambda: caller.audio >= 2, "the greeting")
        switch.turn(False)
        await until(lambda: services.hangups, "the hang-up")

    asyncio.run(with_call(monkeypatch, services, conversation))


@pytest.mark.parametrize("path", ["/voice", "/chat", "/story", "/approve?code=1210", "/play?code=1210"])
def test_no_phone_call_starts_while_closed(path):
    add_example()
    switch.turn(False)

    async def check():
        web, task, port = await serve(server.app)
        try:
            assert (await post_voice(port, "wrong", path))[0] == 403
            return await post_voice(port, signed(path), path)
        finally:
            web.should_exit = True
            await task

    status, twiml = asyncio.run(check())
    assert status == 200 and '<Reject reason="busy"' in twiml and "Stream" not in twiml
    assert not server.passes


@pytest.fixture
def web():
    with TestClient(server.app, base_url="https://testserver") as client:
        yield client


OURS = {"Origin": "https://testserver"}


def test_only_our_page_gets_a_pass_and_only_while_open(web, monkeypatch):
    assert web.post("/talk", headers=OURS).status_code == 503  # no case yet
    add_example()
    assert web.post("/talk").status_code == 403
    assert web.post("/talk", headers={"Origin": "https://elsewhere.example"}).status_code == 403
    assert web.post("/talk?language=xx", headers=OURS).status_code == 403
    assert web.post("/talk", headers=OURS).status_code == 200
    monkeypatch.setattr(config, "MAX_BROWSER_CALLS", 0)
    assert web.post("/talk", headers=OURS).json() == {"problem": "busy"}
    switch.turn(False)
    assert web.post("/talk", headers=OURS).json() == {"problem": "closed"}


def test_the_number_shows_only_while_open(web, monkeypatch):
    add_example()
    monkeypatch.setattr(config, "TWILIO_NUMBER", "+15550100000")
    assert web.get("/lines").json() == {"open": True, "browser": True, "number": "+15550100000", "languages": list(lines.LINES)}
    monkeypatch.setattr(config, "SHOW_NUMBER", False)
    assert web.get("/lines").json()["number"] == ""
    monkeypatch.setattr(config, "SHOW_NUMBER", True)
    switch.turn(False)
    assert web.get("/lines").json() == {"open": False, "browser": False, "number": "", "languages": list(lines.LINES)}


def test_an_unapproved_case_is_not_offered(web):
    add_example()
    cases.save("1210", {**cases.load("1210"), "status": "draft"})
    assert web.get("/lines").json()["browser"] is False
    assert web.post("/talk", headers=OURS).status_code == 503


def test_the_page_and_its_files(web):
    page = web.get("/")
    assert page.status_code == 200 and "$" not in page.text
    files = server.page_files()
    assert 'content="https://testserver/web/share.jpg"' in page.text
    assert "max-age" in web.get(f"{files}/style.css").headers["cache-control"]
    for path in re.findall(r'(?:href|src)="(/web/[^"]+)"', page.text):
        assert web.get(path).status_code == 200, path
    assert web.get("/web/v-old/../../server.py").status_code == 404
    assert web.get("/web/v-old/%2e%2e/server.py").status_code == 404
    for path in ("style.css", "page.js", "talk.js", "tiffin.js", "microphone.js", "share.jpg", "icon.svg"):
        assert web.get(f"/web/{path}").status_code == 200, path


def test_the_game_can_be_installed(web):
    assert 'rel="manifest" href="/web/app.webmanifest"' in web.get("/").text
    reply = web.get("/web/app.webmanifest")
    assert reply.headers["content-type"].startswith("application/manifest+json")
    app = reply.json()
    assert app["start_url"] == app["scope"] == app["id"] == "/" and app["display"] == "standalone"
    assert {"192x192", "512x512"} <= {icon["sizes"] for icon in app["icons"] if "purpose" not in icon}
    for icon in app["icons"]:
        picture = web.get(icon["src"]).content
        width, height = (int.from_bytes(picture[at : at + 4], "big") for at in (16, 20))
        assert picture.startswith(b"\x89PNG") and f"{width}x{height}" == icon["sizes"]


def test_the_offline_page_has_everything_it_needs(web):
    worker = web.get(f"{server.page_files()}/service-worker.js")
    assert worker.headers["service-worker-allowed"] == "/"
    assert "service-worker-allowed" not in web.get("/web/page.js").headers
    kept = {f"/web/{name}" for name in json.loads(re.search(r"FILES = (\[.*?\])", worker.text)[1])}
    page = web.get("/web/offline.html").text
    used = set(re.findall(r'(?:href|src)="(/web/[^"]+)"', page))
    used |= set(re.findall(r'"(/web/[^"]+)"', web.get("/web/offline.js").text))
    assert used | {"/web/offline.html"} == kept
    for path in kept:
        assert web.get(path).status_code == 200, path
    words = json.loads((WEB / "words.json").read_text(encoding="utf-8"))
    for key, text in re.findall(r'data-w="(\w+)"[^>]*>([^<]*)<', page):
        assert text == words["en-IN"][key], key


def test_the_switch_needs_the_password(web, monkeypatch):
    monkeypatch.setattr(config, "SWITCH_PASSWORD", "")
    assert web.get("/switch").status_code == 404
    monkeypatch.setattr(config, "SWITCH_PASSWORD", "short")
    assert web.get("/switch").status_code == 404
    monkeypatch.setattr(config, "SWITCH_PASSWORD", PASSWORD)

    assert web.post("/switch", data={"to": "off"}, headers=OURS).status_code == 403
    assert web.post("/switch", data={"password": "wrong"}, headers=OURS).status_code == 403
    assert web.post("/switch", data={"password": PASSWORD}).status_code == 403
    assert switch.is_open()

    signed_in = web.post("/switch", data={"password": PASSWORD}, headers=OURS)
    assert signed_in.status_code == 200 and "Lines open" in signed_in.text
    assert "Lines closed" in web.post("/switch", data={"to": "off"}, headers=OURS).text
    assert not switch.is_open()
    assert web.post("/switch", data={"to": "on"}).status_code == 403  # another site's page
    assert "Lines open" in web.post("/switch", data={"to": "on"}, headers=OURS).text
    assert switch.is_open()

    monkeypatch.setattr(config, "SWITCH_PASSWORD", PASSWORD + "2")
    assert "Password" in web.get("/switch").text


@pytest.mark.parametrize("text", [None, "", "{}", '{"open": "yes"}', "[1]"])
def test_an_unreadable_switch_is_closed(text):
    switch.STATE.unlink()
    if text is not None:
        switch.STATE.write_text(text)
    assert not switch.is_open()


def test_nobody_is_rung_while_closed(monkeypatch):
    class Reply:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            pass

        def read(self):
            return b'{"open": false}'

    monkeypatch.setattr(phone, "urlopen", lambda *_, **__: Reply())
    with pytest.raises(SystemExit, match="closed"):
        phone.check_lines("https://a.example")


def test_the_page_says_everything_in_every_language_it_offers():
    page = (WEB / "index.html").read_text(encoding="utf-8")
    words = json.loads((WEB / "words.json").read_text(encoding="utf-8"))
    assert list(words) == list(json.loads((WEB / "names.json").read_text(encoding="utf-8")))
    assert set(words) >= set(lines.LINES)
    for key, text in re.findall(r'data-w="(\w+)"[^>]*>([^<]*)<', page):
        assert text.strip() == words["en-IN"][key], key
    for language, said in words.items():
        for key, text in words["en-IN"].items():
            assert said[key].strip(), (language, key)
            assert sorted(re.findall(r"{\w+}", said[key])) == sorted(re.findall(r"{\w+}", text)), (language, key)


def test_the_question_to_take_home_is_a_question_and_goes_in_the_message():
    for language, said in json.loads((WEB / "words.json").read_text(encoding="utf-8")).items():
        assert said["quest"].endswith("?"), language
        assert said["message"].count("{quest}") == 1, language
        assert "WhatsApp" in said["send"], language


def test_a_player_is_told_about_the_ai_and_the_record_beside_the_start_button():
    """The host doesn't say it in a browser call, so this is the only place a player hears of it before speaking."""
    page = (WEB / "index.html").read_text(encoding="utf-8")
    panel = page.split('class="panel before"')[1].split('class="panel during"')[0]
    assert re.search(r'<p [^>]*id="notice" data-w="notice">[^<]+</p>\s*<button [^>]*id="start"', panel)
    assert "hidden" not in panel and "<details" not in panel
    for language, said in json.loads((WEB / "words.json").read_text(encoding="utf-8")).items():
        assert "AI" in said["notice"], language
    assert "#notice" not in (WEB / "style.css").read_text(encoding="utf-8")
