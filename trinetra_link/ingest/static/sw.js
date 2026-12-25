// TriNetra-Link Capture service worker.
// Keeps the app shell (page, manifest, icons) so the app opens instantly and still opens without a
// connection. Every API call (uploads, checks, login) always goes to the network: evidence is never
// served from a cache.
const SHELL = "trinetra-shell-v5";
const SHELL_FILES = ["/", "/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(SHELL).then((c) => c.addAll(SHELL_FILES)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(
    caches.keys().then((keys) => Promise.all(keys.filter((k) => k !== SHELL).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== self.location.origin) return;
  if (!SHELL_FILES.includes(url.pathname)) return;   // API and evidence: network only
  // Network first, so a new version of the page is picked up; fall back to the cached shell offline.
  e.respondWith(
    fetch(e.request)
      .then((r) => { const copy = r.clone(); caches.open(SHELL).then((c) => c.put(e.request, copy)); return r; })
      .catch(() => caches.match(e.request))
  );
});
