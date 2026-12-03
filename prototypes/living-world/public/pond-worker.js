const cacheName = 'living-world-pond-v2';
const htmlTimeoutMs = 2000;
const scope = new URL('./', self.location.href);
const assetRoot = new URL('assets/', scope);
// The same bytes may be requested with or without an Origin header.
const matchOptions = { ignoreVary: true };

self.addEventListener('install', (event) => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', (event) => event.waitUntil(self.clients.claim()));

function shellKey(url) {
  if (url.origin !== scope.origin || ![scope.pathname, `${scope.pathname}index.html`].includes(url.pathname)) return null;
  return url.searchParams.get('engine') === 'phaser' ? new URL('?engine=phaser', scope).href : scope.href;
}

async function fetchShell(request) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), htmlTimeoutMs);
  try {
    const response = await fetch(request, { signal: controller.signal });
    if (response.ok) await response.clone().arrayBuffer();
    return response;
  } catch {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

async function prepare({ page, entry, assets }) {
  const key = shellKey(new URL(page));
  if (!key || !Array.isArray(assets) || !assets.includes(entry)
      || !assets.every((url) => typeof url === 'string' && url.startsWith(assetRoot.href))) return false;

  const cache = await caches.open(cacheName);
  const cached = await Promise.all(assets.map((url) => cache.match(url, matchOptions)));
  const missing = assets.filter((_, index) => !cached[index]);
  if (missing.length) await cache.addAll(missing);

  // Publish a shell only after its assets are available and its entry matches the loaded build.
  const entryPath = new URL(entry).pathname;
  const response = await fetchShell(key);
  if (response?.ok && (await response.clone().text()).includes(entryPath)) {
    await cache.put(key, response);
    return true;
  }
  const previous = await cache.match(key, matchOptions);
  return Boolean(previous && (await previous.text()).includes(entryPath));
}

self.addEventListener('message', (event) => {
  const reply = event.ports[0];
  if (!reply) return;
  event.waitUntil(prepare(event.data).then((ready) => reply.postMessage(ready), () => reply.postMessage(false)));
});

async function loadShell(request, key) {
  const response = await fetchShell(request);
  if (response?.ok) return response;
  const cached = await caches.match(key, { cacheName, ...matchOptions });
  return cached ?? response ?? Response.error();
}

async function loadAsset(request) {
  const cached = await caches.match(request, { cacheName, ...matchOptions });
  return cached ?? fetch(request);
}

self.addEventListener('fetch', (event) => {
  const { request } = event;
  if (request.method !== 'GET') return;
  const key = request.mode === 'navigate' ? shellKey(new URL(request.url)) : null;
  if (key) event.respondWith(loadShell(request, key));
  else if (request.url.startsWith(assetRoot.href)) event.respondWith(loadAsset(request));
});
