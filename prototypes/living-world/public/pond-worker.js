const cacheName = 'living-world-pond-v1';
const entry = new URL('./', self.location.href);
const assets = new URL('assets/', entry);

self.addEventListener('install', (event) => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));

function pondUrl(value) {
  const url = new URL(value);
  return url.href.startsWith(assets.href)
    || (url.origin === entry.origin && [entry.pathname, `${entry.pathname}index.html`].includes(url.pathname));
}

self.addEventListener('message', (event) => {
  const urls = event.data;
  const reply = event.ports[0];
  if (!reply || !Array.isArray(urls) || !urls.every(pondUrl)) return;
  event.waitUntil(caches.open(cacheName).then((cache) => cache.addAll(urls))
    .then(() => reply.postMessage(true), () => reply.postMessage(false)));
});

self.addEventListener('fetch', (event) => {
  if (event.request.method !== 'GET' || !pondUrl(event.request.url)) return;
  event.respondWith(fetch(event.request).catch(async () => {
    // Vite's static response can vary on Origin for a module fetch. The bytes
    // at these same-origin build URLs are identical to the precache fetch.
    const cached = await caches.match(event.request, { cacheName, ignoreVary: true });
    return cached ?? Response.error();
  }));
});
