const CACHE_NAME = "coc-id-community-shell-v10";
const APP_BASE_URL = new URL(".", self.location.href);
const APP_BASE_PATH = APP_BASE_URL.pathname;
const APP_SHELL = [
  "",
  "styles.css",
  "app.js",
  "github-static-client.mjs",
  "manifest.webmanifest",
  "icon.svg",
  "icon-192.png",
  "icon-512.png"
].map(path => new URL(path, APP_BASE_URL).pathname);

self.addEventListener("install", event => {
  event.waitUntil(
    caches.open(CACHE_NAME)
      .then(cache => cache.addAll(APP_SHELL))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys()
      .then(keys => Promise.all(
        keys.filter(key => key.startsWith("coc-id-community-shell-") && key !== CACHE_NAME)
          .map(key => caches.delete(key))
      ))
      .then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== "GET" || url.origin !== self.location.origin) return;
  if (!url.pathname.startsWith(APP_BASE_PATH)) return;

  event.respondWith(
    caches.match(request).then(cached => {
      if (cached) return cached;
      return fetch(request).then(response => {
        if (response.ok && response.type === "basic") {
          const copy = response.clone();
          event.waitUntil(caches.open(CACHE_NAME).then(cache => cache.put(request, copy)));
        }
        return response;
      });
    })
  );
});
