const CACHE_NAME = "personal-budget-v1";
const STATIC_ASSETS = [
  "/",
  "/static/manifest.json",
  "/static/css/app.css",
  "/static/js/api.js",
  "/static/js/views/envelopes.js",
  "/static/js/views/transactions.js",
  "/static/js/views/calendar.js"
];

self.addEventListener("install", (event) => {
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(STATIC_ASSETS))
  );
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => k !== CACHE_NAME).map((k) => caches.delete(k)))
    )
  );
  self.clients.claim();
});

self.addEventListener("fetch", (event) => {
  if (event.request.url.includes("/api/")) return;
  event.respondWith(
    caches.match(event.request).then((cached) => cached || fetch(event.request))
  );
});