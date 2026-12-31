// Shows our own page when the game is opened with no connection. A call needs the internet, so nothing else is
// ever answered from here: a kept copy of the game's own files could hide a fix.
const KEPT = `offline ${self.location.pathname}`; // the address changes whenever a file in web/ does
const FILES = ["offline.html", "offline.css", "offline.js", "words.json", "icon.svg"];

self.addEventListener("install", (event) => {
  self.skipWaiting();
  event.waitUntil((async () => {
    const kept = await caches.open(KEPT);
    // Fetched by the address that changes, so that Cloudflare can't hand over an old one.
    await Promise.all(FILES.map(async (file) => {
      const reply = await fetch(new URL(file, self.location));
      if (!reply.ok) throw new Error(`${file}: ${reply.status}`);
      await kept.put(`/web/${file}`, reply);
    }));
  })());
});

self.addEventListener("activate", (event) => event.waitUntil((async () => {
  for (const name of await caches.keys()) if (name !== KEPT) await caches.delete(name);
})()));

self.addEventListener("fetch", (event) => {
  const { pathname, origin } = new URL(event.request.url);
  if (origin !== self.location.origin || event.request.method !== "GET") return;
  const file = event.request.mode === "navigate" && pathname === "/" ? "/web/offline.html" : pathname;
  if (!FILES.some((name) => file === `/web/${name}`)) return;
  event.respondWith(fetch(event.request).catch(async (error) => {
    const reply = await caches.match(file);
    if (reply) return reply;
    throw error;
  }));
});
