import { createHash } from 'node:crypto';
import { cp, readdir, readFile, rename, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';

const root = fileURLToPath(new URL('..', import.meta.url));
const out = resolve(root, '.world-review/site');
const packSource = process.env.POND_WORLD_PACK;
const sha256 = (bytes) => createHash('sha256').update(bytes).digest('hex');

async function readPack(source) {
  const manifest = JSON.parse(await readFile(resolve(source, 'manifest.json'), 'utf8'));
  if (manifest.version !== 1 || !manifest.packId || JSON.stringify(manifest.bounds) !== '[2400,1460]') {
    throw new Error('Expected a version 1 world pack with 2400 × 1460 bounds.');
  }
  for (const [name, info] of Object.entries(manifest.files)) {
    if (!/^[a-zA-Z0-9-]+\.webp$/.test(name)) throw new Error(`Unsupported image name ${name}`);
    const bytes = await readFile(resolve(source, name));
    if (bytes.length !== info.bytes || sha256(bytes) !== info.sha256) throw new Error(`Image verification failed for ${name}`);
  }
  return manifest;
}

const pack = packSource && await readPack(packSource);
await build({
  root, base: './', publicDir: false, clearScreen: false,
  build: { outDir: out, emptyOutDir: true, rollupOptions: { input: resolve(root, 'world.html') } },
});
await rename(resolve(out, 'world.html'), resolve(out, 'index.html'));

const page = resolve(out, 'index.html');
if (pack) {
  const html = await readFile(page, 'utf8');
  await cp(resolve(packSource, 'manifest.json'), resolve(out, 'world-pack/manifest.json'));
  for (const name of Object.keys(pack.files)) await cp(resolve(packSource, name), resolve(out, 'world-pack', name));
  await writeFile(page, html.replace('</head>', '<meta name="world-art-pack" content="./world-pack/manifest.json"></head>'));
}

const siteFiles = ['index.html', ...(await readdir(resolve(out, 'assets'))).map((name) => `assets/${name}`)];
if (pack) siteFiles.push('world-pack/manifest.json', ...Object.keys(pack.files).map((name) => `world-pack/${name}`));
const contentKeys = await Promise.all(siteFiles.map(async (name) => sha256(await readFile(resolve(out, name)))));
const revision = sha256(contentKeys.join('')).slice(0, 12);
const worker = `
const prefix = 'living-pond-world-v1-';
const cacheName = prefix + ${JSON.stringify(revision)};
const files = ${JSON.stringify(siteFiles)};
const page = new URL('index.html', self.registration.scope).href;
self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(cacheName).then((cache) => cache.addAll(files)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (event) => {
  event.waitUntil(caches.keys().then((keys) => Promise.all(keys.filter((key) =>
    key.startsWith(prefix) && key !== cacheName).map((key) => caches.delete(key)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);
  if (event.request.method !== 'GET' || !url.href.startsWith(self.registration.scope)) return;
  if (event.request.mode === 'navigate' && [new URL('.', page).pathname, new URL(page).pathname].includes(url.pathname)) {
    event.respondWith(fetch(event.request).catch(() => caches.match(page)));
    return;
  }
  if (files.some((name) => new URL(name, self.registration.scope).href === url.href)) {
    event.respondWith(caches.open(cacheName).then(async (cache) =>
      await cache.match(event.request) ?? fetch(event.request)));
  }
});
`;
await writeFile(resolve(out, 'world-worker.js'), worker);
console.log(`World preview staged at ${out}`);
