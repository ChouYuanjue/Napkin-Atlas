const SHELL = "napkin-shell-complete-v3",
  SAVED = "napkin-saved-complete-v2";
const FILES = [
  "./",
  "index.html",
  "style.css",
  "app.js?v=complete-2",
  "catalog.json?v=complete-2",
  "mark.svg",
  "about.html",
  "compactness.html",
  "studies.html",
  "studies.js",
  "vendor/pdf.min.mjs",
  "vendor/pdf.worker.min.mjs",
];
self.addEventListener("install", (e) =>
  e.waitUntil(
    caches
      .open(SHELL)
      .then((c) => c.addAll(FILES))
      .then(() => self.skipWaiting()),
  ),
);
self.addEventListener("activate", (e) =>
  e.waitUntil(
    caches
      .keys()
      .then((keys) =>
        Promise.all(
          keys
            .filter((k) => k.startsWith("napkin-shell-") && k !== SHELL)
            .map((k) => caches.delete(k)),
        ),
      )
      .then(() => self.clients.claim()),
  ),
);
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (u.pathname.includes("/books/")) {
    e.respondWith(
      caches
        .open(SAVED)
        .then(async (c) => (await c.match(e.request.url)) || fetch(e.request)),
    );
    return;
  }
  if (
    !FILES.some(
      (p) => new URL(p, self.registration.scope).pathname === u.pathname,
    )
  )
    return;
  e.respondWith(
    fetch(e.request)
      .then((r) => {
        if (r.ok) {
          const clone = r.clone();
          caches.open(SHELL).then((c) => c.put(e.request, clone));
        }
        return r;
      })
      .catch(() => caches.match(e.request).then((r) => r || Response.error())),
  );
});
