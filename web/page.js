import { call, Problem } from "./talk.js";

const $$ = (selector) => [...document.querySelectorAll(selector)];
const $ = (id) => document.getElementById(id);
const body = document.body, panel = $("call"), page = $("page");
// Each has a box of the tiffin carrier. Paati's is the last, and opens only at the very end.
const BOXES = ["Murugan", "Meenakshi Akka", "Selvam", "Paati"], STORYTELLER = "Paati", CLUES = 6;

// Is anyone there?
let lines = { open: false, browser: false, number: "" };
async function checkLines() {
  try {
    lines = await (await fetch("/lines", { cache: "no-store" })).json();
  } catch {
    lines = { open: false, browser: false, number: "" };
  }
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
}
addEventListener("scroll", follow, { passive: true });
addEventListener("resize", follow);
follow();
import("./tiffin.js").then(({ show }) => show($("tiffin"))).then((made) => { tiffin = made; follow(); }).catch((error) => console.warn("No tiffin carrier:", error));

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
  if (heardEnding) return ended("Case closed", "You found all six clues, and Paati told you the rest. This Paati was made up. In your own family’s case, only the person who lived it can tell you. Who will you ring?", "Play again");
  if (found === CLUES) return ended("You found everything", "Only Paati knows how it ends, and you hung up just before she picked up. Next time, stay on the line.", "Play again");
  const names = left.length > 1 ? `${left.slice(0, -1).join(", ")} and ${left.at(-1)} still know` : `${left[0]} still knows`;
  ended("So, what really happened?", found
    ? `You found ${found} of ${CLUES} clues. ${names} something you haven’t heard. Find every clue, and you’ll be put through to Paati for the ending.`
    : "Nobody gave you a clue this time. Ask what they saw, and who else was there.", "Play again");
}

function listClues(clues, holders = []) {
  found = clues.length;
  left = holders;
  $("clues-title").textContent = `Clues, ${found} of ${CLUES}`;
  $("left").textContent = found === CLUES ? "You’ve found everything." : left.length ? `Still holding something back: ${left.join(", ")}` : "";
  $("clues").replaceChildren(...clues.toReversed().map(({ from, fact }) => {
    const item = document.createElement("li"), name = document.createElement("b");
    name.textContent = from;
    item.append(name, fact);
    return item;
  }));
}

async function start() {
  const mine = ++attempt;
  const language = document.querySelector("[name=language]:checked").value;
  $("who").textContent = "Setting the scene";
  $("line").textContent = "Your browser may ask to use the microphone.";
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
      message(message) {
        if (mine !== attempt) return;
        if (message.type === "heard") $("heard").textContent = message.text;
        if (message.type !== "line") return;
        const box = BOXES.indexOf(message.who);
        if (message.who === STORYTELLER) heardEnding = true;
        $("who").textContent = box < 0 ? "Your host" : message.who === STORYTELLER ? "Paati, played by an AI" : message.who;
        $("line").textContent = message.text;
        tiffin?.speaking(box < 0 ? null : box);
        listClues(message.clues, message.left);
      },
      async end() {
        if (mine !== attempt) return;
        await checkLines();
        if (lines.open) goodbye();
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
