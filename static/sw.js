// App-shell only. Private photos/media are NEVER cached.
const CACHE = "memoryvault-shell-v0.1.0";
const SHELL = ["/static/app.css", "/static/app.js", "/static/icons/icon-192.png", "/manifest.webmanifest"];
self.addEventListener("install", e => e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL))));
self.addEventListener("activate", e => e.waitUntil(caches.keys().then(keys =>
  Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))));
self.addEventListener("fetch", e => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.pathname.startsWith("/media/") ||
      url.pathname.startsWith("/thumb/") || url.pathname.startsWith("/share/") ||
      url.pathname.startsWith("/api/")) return; // network only, never cache private data
  if (SHELL.includes(url.pathname)) {
    e.respondWith(caches.match(e.request).then(hit => hit || fetch(e.request)));
  }
});
