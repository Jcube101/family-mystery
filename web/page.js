import { call, Problem } from "./talk.js";

const $$ = (selector) => [...document.querySelectorAll(selector)];
const $ = (id) => document.getElementById(id);
const body = document.body, panel = $("call"), page = $("page");
// Each has a box of the tiffin carrier. Paati's is the last, and opens only at the very end.
const BOXES = ["Murugan", "Meenakshi", "Selvam", "Paati"], STORYTELLER = "Paati", CLUES = 6;

// What each is called in every language. The game speaks from the same list.
const NAMES = await (await fetch(new URL("names.json", import.meta.url))).json();
let language = "en-IN";
const called = (who) => NAMES[language][who] ?? who;
const inEnglish = (who) => NAMES["en-IN"][who] ?? who;

function offerLanguages(codes) {
  const picker = document.querySelector("#call fieldset");
  const offered = codes.filter((code) => NAMES[code]);
  if (offered.join() === $$("[name=language]").map((input) => input.value).join()) return;
  picker.querySelectorAll("label").forEach((label) => label.remove());
  if (!offered.includes(language)) language = "en-IN";
  for (const code of offered) {
    const label = document.createElement("label"), input = document.createElement("input"), name = document.createElement("span");
    Object.assign(input, { type: "radio", name: "language", value: code, checked: code === language });
    name.lang = code;
    name.textContent = NAMES[code].language;
    label.append(input, name);
    picker.append(label);
  }
}
document.querySelector("#call fieldset").addEventListener("change", ({ target }) => {
  language = target.value;
  tiffin?.engrave(BOXES.map(called));
});

// Is anyone there?
let lines = { open: false, browser: false, number: "" };
async function checkLines() {
  try {
    lines = await (await fetch("/lines", { cache: "no-store" })).json();
  } catch {
    lines = { open: false, browser: false, number: "" };
  }
  if (panel.hidden) offerLanguages(lines.languages ?? ["en-IN", "ta-IN", "hi-IN"]);
  body.dataset.lines = lines.open ? "open" : "closed";
  const [status] = $$("[data-status]");
  status.textContent = lines.open ? "Lines open" : "Lines closed right now. We open them for demos.";
  if (lines.number) {
    const link = document.createElement("a");
    link.href = `tel:${lines.number}`;
    link.textContent = lines.number.replace(/^\+1(\d{3})(\d{3})(\d{4})$/, "+1 $1 $2 $3");
    status.replaceChildren("Lines open. Or ring ", link, " and give the code 1210");
  }
  for (const button of $$("[data-play]")) button.disabled = !lines.browser;
}
checkLines();
setInterval(() => document.hidden || checkLines(), 30000);
document.addEventListener("visibilitychange", () => document.hidden || checkLines());

// The tiffin carrier follows the scroll. The page reads fine without it.
let tiffin = null;
const scenes = $$(".scene"), solid = document.querySelector(".solid");
// The train pulls through as the page scrolls. Where that wouldn't suit, it's a row to swipe instead.
const train = document.querySelector(".family"), track = train.querySelector(".track");
const roomy = matchMedia("(min-height: 560px) and (prefers-reduced-motion: no-preference)");
let distance = 0;
function couple() {
  train.style.setProperty("--pull", "0px"); // measured standing still
  train.classList.toggle("rides", roomy.matches);
  if (roomy.matches) { track.scrollLeft = 0; track.removeAttribute("tabindex"); }
  else track.tabIndex = 0;
  distance = track.scrollWidth - track.clientWidth;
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
import("./tiffin.js").then(({ show }) => show($("tiffin"), BOXES.map(called))).then((made) => { tiffin = made; follow(); }).catch((error) => console.warn("No tiffin carrier:", error));

// The call
const AFTER = {
  microphone: ["We can’t hear you", "Allow the microphone for this page, then try again."],
  browser: ["This browser can’t make the call", "Try a current version of Chrome, Edge, Safari or Firefox."],
  closed: ["The lines have just closed", "They’re only open part of the time. Please come back later."],
  busy: ["Every line is busy", "Give it a few minutes and try again."],
  broken: ["The call didn’t go through", "Check your connection and try again."],
};
let current = null, attempt = 0, found = 0, left = [], heardEnding = false;

function state(name, status) {
  panel.dataset.state = name;
  $("call-status").textContent = status;
}

function show(open) {
  body.classList.toggle("in-call", open);
  panel.hidden = !open;
  page.inert = open;
  page.style.visibility = open ? "hidden" : "";
  tiffin?.call(open);
  if (!open) follow();
}

function ended(title, text, again = "Try again") {
  current = null;
  state("after", "Call ended");
  $("after-title").textContent = title;
  $("after-text").textContent = text;
  $("again").textContent = again;
  tiffin?.call(true);
  $("after-title").focus();
}

function goodbye() {
  current?.stop();
  if (heardEnding) return ended("Case closed", "You found all six clues and heard the ending. This story was made up. Whose true story would you ask for?", "Play again");
  if (found === CLUES) return ended("You found everything", "You hung up just before Grandma told you the ending. Next time, stay on the line.", "Play again");
  const names = left.map(inEnglish), ask = names.length > 1 ? `${names.slice(0, -1).join(", ")} and ${names.at(-1)}` : names[0];
  ended("So, what really happened?", found
    ? `You found ${found} of ${CLUES} clues. ${ask} can tell you more. Find every clue, and you’ll be put through to Grandma for the ending.`
    : "Nobody gave you a clue this time. Ask what they saw, and who else was there.", "Play again");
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

function listClues(clues, holders = []) {
  found = clues.length;
  left = holders;
  $("clues-title").textContent = `Clues, ${found} of ${CLUES}`;
  $("left").textContent = found === CLUES ? "You’ve found everything." : left.length ? `Keep asking ${left.map(called).join(", ")}.` : "";
  $("clues").replaceChildren(...clues.toReversed().map(({ from, fact }) => {
    const item = document.createElement("li"), name = document.createElement("b");
    name.textContent = called(from);
    item.append(name, fact);
    return item;
  }));
}

// Whose turn it is. The game hears nothing until the opening is over, so the page says when to speak.
const PAUSE = 0.9; // seconds of quiet that mean they've finished, and not only drawn breath
let speaker = null, opened = false, answering = 0;
function turn() {
  if (!current) return;
  const silence = current.silence(), waiting = performance.now() < answering;
  const yours = silence !== null && silence > PAUSE && !waiting;
  if (yours) opened = true;
  let text = "";
  if (!opened) text = "The host is setting the scene. Your turn is next.";
  else if (yours && found < CLUES && !heardEnding) {
    const [first, second, third] = BOXES.map(called);
    text = $("mute").getAttribute("aria-pressed") === "true" ? "Your turn, but you’re muted."
      : BOXES.includes(speaker) ? `Your turn. Ask ${called(speaker)} something, or call someone else.`
      : `Your turn. Say ${first}, ${second} or ${third}.`;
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
  $("who").textContent = "Setting the scene";
  read("Your browser may ask to use the microphone.");
  $("heard").textContent = "";
  $("mute").setAttribute("aria-pressed", "false");
  $("mute").textContent = "Mute";
  heardEnding = false;
  listClues([]);
  state("connecting", "Connecting");
  $("hang-up").focus();
  try {
    const made = await call(language, {
      cancelled: () => mine !== attempt,
      retrying() { if (mine === attempt) state("connecting", "Connection dropped, trying again"); },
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
        $("who").textContent = box < 0 ? "Your host" : message.who === STORYTELLER ? `${called(message.who)}, played by an AI` : called(message.who);
        read(message.text);
        tiffin?.speaking(box < 0 ? null : box);
        listClues(message.clues, message.left);
      },
      async end(answered) {
        if (mine !== attempt) return;
        await checkLines();
        if (lines.open && !answered) ended(...AFTER.broken);
        else if (lines.open) goodbye();
        else ended(...AFTER.closed);
      },
    });
    if (mine !== attempt) return made.stop();
    current = made;
    state("live", "On the line");
    tiffin?.call(true, made.loudness);
  } catch (error) {
    if (mine !== attempt) return;
    if (!(error instanceof Problem)) console.error(error);
    ended(...(AFTER[error.kind] ?? AFTER.broken));
    checkLines();
  }
}

let opener = null;
for (const button of $$("[data-play]")) button.addEventListener("click", () => {
  opener = button;
  show(true);
  state("before", "Ready when you are");
  $("call-title").focus();
});
$("start").addEventListener("click", start);
$("again").addEventListener("click", start);
$("hang-up").addEventListener("click", () => { attempt++; goodbye(); });
$("mute").addEventListener("click", ({ currentTarget: button }) => {
  const muted = button.getAttribute("aria-pressed") !== "true";
  button.setAttribute("aria-pressed", muted);
  button.textContent = muted ? "Muted" : "Mute";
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
