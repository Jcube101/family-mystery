import { call, Problem } from "./talk.js";

const $$ = (selector) => [...document.querySelectorAll(selector)];
const $ = (id) => document.getElementById(id);
const body = document.body, panel = $("call"), page = $("page");
// Each has a box of the tiffin carrier. Paati's is the last, and opens only at the very end.
const BOXES = ["Murugan", "Meenakshi", "Selvam", "Paati"], STORYTELLER = "Paati", CLUES = 6;

// What each is called in every language, and what the page says. The game reads the same names.
const [NAMES, WORDS] = await Promise.all(["names.json", "words.json"].map(async (file) => (await fetch(new URL(file, import.meta.url))).json()));
let language = "en-IN", tiffin = null;
const called = (who) => NAMES[language][who] ?? who;
const say = (key, parts = {}) => WORDS[language][key].replace(/{(\w+)}/g, (_, part) => parts[part]);

function speak(code) {
  language = code;
  body.dataset.language = code;
  const fill = (element, text) => { element.textContent = text; element.lang = code; };
  for (const element of $$("[data-w]")) fill(element, say(element.dataset.w));
  for (const element of $$("[data-name]")) fill(element, called(element.dataset.name));
  // Station boards carry the local language, then Hindi, then English.
  const local = ["en-IN", "hi-IN"].includes(code) ? "ta-IN" : code;
  $("local").textContent = WORDS[local].title;
  $("local").lang = local;
  $("heard").dataset.you = say("you");
  for (const input of $$("[name=language]")) input.checked = input.value === code;
  for (const button of $$(".tongues button")) button.setAttribute("aria-pressed", button.value === code);
  const picked = document.querySelector(".tongues [aria-pressed=true]");
  if (picked) picked.parentElement.scrollLeft = picked.offsetLeft - picked.parentElement.offsetLeft - 24;
  if (panel.dataset.state === "before") $("call-status").textContent = say("ready");
  showLines();
  tiffin?.engrave(BOXES.map(called));
  makeRoom();
}

function choose(code) {
  speak(code);
  try { localStorage.setItem("language", code); } catch { /* it's only a convenience */ }
}

// The last choice, or the browser's own language.
function preferred(offered) {
  let kept = null;
  try { kept = localStorage.getItem("language"); } catch { /* storage may be off */ }
  const own = (navigator.language ?? "").toLowerCase().replace(/^or\b/, "od").split("-")[0];
  return [kept, `${own}-IN`].find((code) => offered.includes(code)) ?? "en-IN";
}

let offered = [];
function offerLanguages(codes) {
  codes = codes.filter((code) => NAMES[code] && WORDS[code]);
  if (codes.join() === offered.join()) return;
  const first = !offered.length;
  offered = codes;
  const picker = document.querySelector("#call fieldset");
  picker.querySelectorAll("label").forEach((label) => label.remove());
  picker.append(...offered.map((code) => {
    const label = document.createElement("label"), input = document.createElement("input"), name = document.createElement("span");
    Object.assign(input, { type: "radio", name: "language", value: code });
    name.lang = code;
    name.textContent = NAMES[code].language;
    label.append(input, name);
    return label;
  }));
  document.querySelector(".tongues").replaceChildren(...offered.map((code) => {
    const button = document.createElement("button");
    Object.assign(button, { type: "button", value: code, lang: code, textContent: NAMES[code].language });
    button.addEventListener("click", () => choose(code));
    return button;
  }));
  speak(first ? preferred(offered) : offered.includes(language) ? language : "en-IN");
}
document.querySelector("#call fieldset").addEventListener("change", ({ target }) => choose(target.value));

// Is anyone there?
let lines = null;
const CLOSED = { open: false, browser: false, number: "" };
function showLines() {
  if (!lines) return;
  body.dataset.lines = lines.open ? "open" : "closed";
  const [status] = $$("[data-status]");
  status.lang = language;
  status.textContent = say(lines.open ? "open" : "closed");
  if (lines.number) {
    const link = document.createElement("a"), [before, after] = WORDS[language].ring.split("{number}");
    link.href = `tel:${lines.number}`;
    link.textContent = lines.number.replace(/^\+1(\d{3})(\d{3})(\d{4})$/, "+1 $1 $2 $3");
    status.append(` · ${before}`, link, after);
  }
  for (const button of $$("[data-play]")) button.disabled = !lines.browser;
}
// Says whether the answer came.
async function checkLines() {
  let known = true;
  try {
    lines = await (await fetch("/lines", { cache: "no-store", signal: AbortSignal.timeout(8000) })).json();
  } catch {
    lines = CLOSED;
    known = false;
  }
  if (panel.hidden) offerLanguages(lines.languages ?? (offered.length ? offered : Object.keys(NAMES)));
  showLines();
  return known;
}

// The tiffin carrier follows the scroll. The page reads fine without it.
const scenes = $$(".scene"), solid = document.querySelector(".solid");
// The train pulls through as the page scrolls. On a phone it runs down the page, and
// where neither suits, it's a row to swipe.
const train = document.querySelector(".family"), track = train.querySelector(".track");
const roomy = matchMedia("(min-width: 801px) and (min-height: 560px) and (prefers-reduced-motion: no-preference)");
// The words of each scene differ in length by language, and the carrier fits above them.
function makeRoom() {
  tiffin?.leave(scenes.map((scene) => {
    const words = scene.firstElementChild, top = words.querySelector("h1, h2, h3").getBoundingClientRect().top;
    return (top - words.getBoundingClientRect().top) / innerHeight;
  }), document.querySelector(".tongues").offsetHeight / innerHeight);
}
function makeCallRoom() {
  const words = $$("#call .panel").find((words) => words.offsetHeight);
  if (!words) return;
  const { top, right } = words.getBoundingClientRect(), { left } = document.querySelector("#call aside").getBoundingClientRect();
  tiffin?.leaveInCall(top / innerHeight, { middle: (left + right) / 2 / innerWidth, width: Math.max(left - right, 1) / innerWidth });
}
let distance = 0;
function couple() {
  train.style.setProperty("--pull", "0px"); // measured standing still
  train.classList.toggle("rides", roomy.matches);
  if (roomy.matches) track.scrollLeft = 0;
  distance = track.scrollWidth - track.clientWidth;
  if (roomy.matches || distance < 2) track.removeAttribute("tabindex");
  else track.tabIndex = 0;
  makeRoom();
  follow();
}

function follow() {
  const middle = innerHeight / 2;
  let place = 0;
  scenes.forEach((scene, i) => {
    const { top, height } = scene.getBoundingClientRect();
    // Each scene holds still for most of its length, then hands over to the next.
    const change = Math.min(Math.max((middle - top) / (innerHeight * 0.5) + 0.5, 0), 1);
    if (i && top < middle + innerHeight * 0.25) place = i - 1 + change;
    else if (!i && height) place = 0;
  });
  if (!body.classList.contains("in-call")) body.dataset.scene = Math.round(place);
  tiffin?.scrollTo(place);
  tiffin?.cover(solid.getBoundingClientRect().top <= 0);
  if (train.classList.contains("rides")) {
    const { top, height } = train.getBoundingClientRect();
    const gone = Math.min(Math.max(-top / (height - innerHeight), 0), 1);
    train.style.setProperty("--pull", `${gone * distance}px`);
  }
}
addEventListener("scroll", follow, { passive: true });
addEventListener("resize", couple);
couple();
import("./tiffin.js").then(({ show }) => show($("tiffin"), BOXES.map(called))).then((made) => { tiffin = made; makeRoom(); follow(); }).catch((error) => console.warn("No tiffin carrier:", error));

// The call
const PROBLEMS = ["mic", "browser", "closed", "busy", "broken"];
const after = (kind) => [say(`${kind}T`), say(`${kind}B`)];
let current = null, attempt = 0, found = 0, left = [], heardEnding = false;

function state(name, status) {
  panel.dataset.state = name;
  $("call-status").textContent = say(status);
}

function show(open) {
  body.classList.toggle("in-call", open);
  panel.hidden = !open;
  page.inert = open;
  page.style.visibility = open ? "hidden" : "";
  tiffin?.call(open);
  if (!open) follow();
}

function ended(title, text, again = "again") {
  current = null;
  state("after", "over");
  $("after-title").textContent = title;
  $("after-text").textContent = text;
  $("again").textContent = say(again);
  for (const id of ["quest", "send"]) $(id).hidden = true;
  tiffin?.call(true);
  $("after-title").focus();
}

// The story ends with one of the player's own to ask for. Nothing is sent until they pick someone in WhatsApp.
function solved() {
  ended(...after("solved"), "replay");
  const quest = say("quest");
  $("quest").textContent = quest;
  $("send").textContent = say("send");
  $("send").href = `https://wa.me/?text=${encodeURIComponent(say("message", { quest }))}`;
  for (const id of ["quest", "send"]) $(id).hidden = false;
}

function goodbye() {
  current?.stop();
  if (heardEnding) return solved();
  if (found === CLUES) return ended(...after("near"), "replay");
  const parts = { found, total: CLUES, names: left.map(called).join(", ") };
  ended(say("someT"), found ? say("someB", parts) : say("noneB"), "replay");
}

// Long lines scroll by themselves, at about the speed they're spoken, until the reader takes over.
const quiet = matchMedia("(prefers-reduced-motion: reduce)");
let reading = 0;
function read(text) {
  const line = $("line");
  cancelAnimationFrame(reading);
  line.textContent = text;
  line.scrollTop = 0;
  if (quiet.matches || line.scrollHeight <= line.clientHeight + 4) return;
  const began = performance.now(), seconds = text.length / 12.5, shown = line.clientHeight / line.scrollHeight;
  const turn = (now) => {
    // Keep the words being spoken around the middle.
    const spoken = (now - began) / 1000 / seconds;
    line.scrollTop = (spoken - shown / 2) * line.scrollHeight;
    if (spoken < 1) reading = requestAnimationFrame(turn);
  };
  reading = requestAnimationFrame(turn);
}
for (const kind of ["wheel", "pointerdown", "touchstart", "keydown"]) $("line").addEventListener(kind, () => cancelAnimationFrame(reading), { passive: true });

// A phone in a call has room for the newest clue. The rest open from the heading.
function showEvery(yes) {
  $("every").setAttribute("aria-expanded", yes);
  panel.classList.toggle("reading", yes);
}
$("every").addEventListener("click", () => showEvery($("every").getAttribute("aria-expanded") !== "true"));

function listClues(clues, holders = []) {
  found = clues.length;
  left = holders;
  $("clues-title").textContent = say(found ? "clues" : "who", { found, total: CLUES });
  $("left").textContent = found === CLUES ? say("all") : found && left.length ? say("more", { names: left.map(called).join(", ") }) : "";
  // Until the first clue there's room to say what to ask, for anyone who came straight here.
  const known = found ? clues.toReversed().map(({ from, fact }) => [from, fact])
    : [["Murugan", say("mHint")], ["Meenakshi", say("kHint")], ["Selvam", say("sHint")]];
  $("clues").classList.toggle("asking", !found);
  $("clues").classList.toggle("many", found > 3);
  $("every").hidden = found < 2;
  if (found < 2) showEvery(false);
  $("clues").replaceChildren(...known.map(([who, words]) => {
    const item = document.createElement("li"), name = document.createElement("b");
    name.textContent = called(who);
    item.append(name, words);
    return item;
  }));
  fade();
}
// The list fades out where there's more of it to scroll to, so that no line looks cut.
function fade() {
  const list = $("clues");
  list.classList.toggle("longer", list.scrollHeight - list.scrollTop - list.clientHeight > 4);
}
$("clues").addEventListener("scroll", fade);
addEventListener("resize", fade);

// Whose turn it is. The game hears nothing until the opening is over, so the page says when to speak.
const PAUSE = 1.2; // seconds of quiet that mean they've finished, and not only drawn breath
let speaker = null, opened = false, answering = 0;
function turn() {
  if (!panel.hidden) makeCallRoom();
  if (!current) return;
  const silence = current.silence(), waiting = performance.now() < answering;
  const yours = silence !== null && silence > PAUSE && !waiting;
  if (yours) opened = true;
  let text = "";
  if (!opened) text = say("wait");
  else if (yours && found < CLUES && !heardEnding) {
    const [first, second, third] = BOXES.map(called);
    text = $("mute").getAttribute("aria-pressed") === "true" ? say("unmute")
      : BOXES.includes(speaker) ? say("listening", { who: called(speaker) })
      : say("pick", { a: first, b: second, c: third });
  }
  if ($("turn").textContent !== text) $("turn").textContent = text;
  $("turn").classList.toggle("yours", opened && !!text);
}
setInterval(turn, 200);

async function start() {
  const mine = ++attempt;
  speaker = null;
  opened = false;
  answering = 0;
  $("turn").textContent = "";
  $("turn").classList.remove("yours");
  $("who").textContent = say("setting");
  read(say("allow"));
  $("heard").textContent = "";
  $("mute").setAttribute("aria-pressed", "false");
  $("mute").textContent = say("mute");
  heardEnding = false;
  listClues([]);
  state("connecting", "connecting");
  $("hang-up").focus();
  try {
    const made = await call(language, {
      cancelled: () => mine !== attempt,
      retrying() { if (mine === attempt) state("connecting", "retrying"); },
      message(message) {
        if (mine !== attempt) return;
        if (message.type === "heard") {
          $("heard").textContent = message.text;
          opened = true;
          answering = performance.now() + 6000; // they're thinking of a reply
        }
        if (message.type !== "line") return;
        const box = BOXES.indexOf(message.who);
        speaker = message.who;
        answering = performance.now() + 3000; // the words come just before the voice
        if (message.who === STORYTELLER) heardEnding = true;
        $("who").textContent = box < 0 ? say("host") : called(message.who);
        read(message.text);
        tiffin?.speaking(box < 0 ? null : box);
        listClues(message.clues, message.left);
      },
      async end(answered) {
        if (mine !== attempt) return;
        if (answered) goodbye();
        else ended(...after("broken"));
        // If the lines were closed on the player, say so, but don't keep them waiting to find out.
        if (await checkLines() && !lines.open && mine === attempt && !heardEnding) ended(...after("closed"));
      },
    });
    if (mine !== attempt) return made.stop();
    current = made;
    state("live", "live");
    tiffin?.call(true, made.loudness);
  } catch (error) {
    if (mine !== attempt) return;
    if (!(error instanceof Problem)) console.error(error);
    ended(...after(PROBLEMS.includes(error.kind) ? error.kind : "broken"));
    checkLines();
  }
}

let opener = null;
for (const button of $$("[data-play]")) button.addEventListener("click", () => {
  opener = button;
  show(true);
  state("before", "ready");
  $("call-title").focus();
});
$("start").addEventListener("click", start);
$("again").addEventListener("click", start);
$("hang-up").addEventListener("click", () => { attempt++; goodbye(); });
$("mute").addEventListener("click", ({ currentTarget: button }) => {
  const muted = button.getAttribute("aria-pressed") !== "true";
  button.setAttribute("aria-pressed", muted);
  button.textContent = say(muted ? "muted" : "mute");
  current?.mute(muted);
});
function leave() {
  attempt++;
  current?.stop();
  current = null;
  show(false);
  opener?.focus({ preventScroll: true });
}
$("leave").addEventListener("click", leave);
addEventListener("keydown", (event) => { if (event.key === "Escape" && !panel.hidden && !current) leave(); });

// The game can be installed. A browser that offers it does so here, and never in the middle of a call.
let offer = null;
function offerInstall(event) {
  offer = event;
  $("install").hidden = !event;
}
addEventListener("beforeinstallprompt", (event) => { event.preventDefault(); offerInstall(event); });
addEventListener("appinstalled", () => offerInstall(null));
$("install").addEventListener("click", () => {
  offer?.prompt(); // each offer works once, and the browser makes another if it's turned down
  offerInstall(null);
});
navigator.serviceWorker?.register(new URL("service-worker.js", import.meta.url), { scope: "/" })
  .catch((error) => console.warn("No offline page:", error));

// Everything is in place, so the page can speak.
checkLines();
setInterval(() => document.hidden || checkLines(), 30000);
document.addEventListener("visibilitychange", () => document.hidden || checkLines());
