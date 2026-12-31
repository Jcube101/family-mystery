// Says it in the language picked last, and goes back to the game once there's a connection.
// A phone can say it's online when nothing gets through, so this asks the app itself.
async function goBack() {
  if (document.hidden) return;
  try {
    if ((await fetch("/lines", { cache: "no-store", signal: AbortSignal.timeout(4000) })).ok) location.reload();
  } catch { /* not yet */ }
}
setInterval(goBack, 5000);
document.addEventListener("visibilitychange", goBack);
let language = null;
try { language = localStorage.getItem("language"); } catch { /* storage may be off */ }
const words = (await (await fetch("/web/words.json")).json())[language];
if (words) for (const element of document.querySelectorAll("[data-w]")) {
  element.textContent = words[element.dataset.w];
  element.lang = language;
}
