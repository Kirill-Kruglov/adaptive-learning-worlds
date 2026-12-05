import { createServer } from 'node:http';
import { spawn } from 'node:child_process';
import { mkdir, open, readFile, rm } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { LocalStorage } from './src/storage.mjs';
import { Studio, StudioError } from './src/studio.mjs';
import { MockWorker } from './src/worker.mjs';
import { UbuntuWorker, workerEndpoint } from './src/ubuntu-worker.mjs';

const webRoot = fileURLToPath(new URL('./web/', import.meta.url));
const assets = {
  '/': ['index.html', 'text/html; charset=utf-8'],
  '/app.js': ['app.js', 'text/javascript; charset=utf-8'],
  '/client.js': ['client.js', 'text/javascript; charset=utf-8'],
  '/view.js': ['view.js', 'text/javascript; charset=utf-8'],
  '/style.css': ['style.css', 'text/css; charset=utf-8'],
};

async function bodyOf(request, limit = 17 * 1024 * 1024) {
  if (!/^application\/json(?:;|$)/i.test(request.headers['content-type'] ?? '')) {
    throw new StudioError(415, 'CONTENT_TYPE', 'Send a JSON request.');
  }
  const parts = [];
  let count = 0;
  for await (const part of request) {
    count += part.length;
    if (count > limit) throw new StudioError(413, 'TOO_LARGE', 'The selected file is larger than the local import limit.');
    parts.push(part);
  }
  try {
    const value = JSON.parse(Buffer.concat(parts));
    if (!value || typeof value !== 'object' || Array.isArray(value)) throw new TypeError();
    return value;
  } catch {
    throw new StudioError(400, 'INVALID_JSON', 'Studio could not read that request.');
  }
}

function json(response, status, payload) {
  response.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  response.end(JSON.stringify(payload));
}

function sendMedia(request, response, bytes, mediaType) {
  const headers = { 'Content-Type': mediaType, 'Accept-Ranges': 'bytes' };
  const range = request.headers.range;
  if (!range) {
    response.writeHead(200, { ...headers, 'Content-Length': bytes.length }).end(bytes);
    return;
  }
  const match = /^bytes=(\d*)-(\d*)$/.exec(range);
  const start = match?.[1] ? Number(match[1]) : Math.max(0, bytes.length - Number(match?.[2]));
  const last = match?.[1] && match[2] ? Math.min(bytes.length - 1, Number(match[2])) : bytes.length - 1;
  if (!match || (!match[1] && !match[2]) || !Number.isSafeInteger(start) || start > last) {
    response.writeHead(416, { 'Content-Range': 'bytes */' + bytes.length }).end();
    return;
  }
  response.writeHead(206, { ...headers, 'Content-Range': 'bytes ' + start + '-' + last + '/' + bytes.length,
    'Content-Length': last - start + 1 }).end(bytes.subarray(start, last + 1));
}

async function api(studio, request, response, url) {
  const get = request.method === 'GET';
  const post = request.method === 'POST';
  if (url.pathname === '/api/capabilities' && get) return json(response, 200, await studio.capabilities());
  if (url.pathname === '/api/projects') {
    if (get) return json(response, 200, await studio.projects());
    if (post) return json(response, 201, await studio.create(await bodyOf(request)));
  }
  const route = /^\/api\/projects\/(project-[a-f0-9-]{36})(?:\/(.*))?$/.exec(url.pathname);
  if (!route) return false;
  const [, id, path = ''] = route;
  if (get && path === '') return json(response, 200, await studio.project(id));
  if (get && path.startsWith('media/')) {
    const file = await studio.output(id, path.slice(6));
    return sendMedia(request, response, file.bytes, file.media_type);
  }
  const download = /^exports\/(export-[a-f0-9-]{36})$/.exec(path);
  if (get && download) {
    const bytes = await studio.exported(id, download[1]);
    response.writeHead(200, {
      'Content-Type': 'application/zip', 'Content-Disposition': 'attachment; filename="asset-studio-' + download[1] + '.zip"',
      'Content-Length': bytes.length,
    }).end(bytes);
    return;
  }
  const job = /^jobs\/(job-[a-f0-9-]{36})(\/cancel)?$/.exec(path);
  if (job && get && !job[2]) return json(response, 200, await studio.job(id, job[1]));
  if (job && post && job[2]) {
    await bodyOf(request);
    return json(response, 200, await studio.cancel(id, job[1]));
  }
  if (!post) return false;
  const event = {
    references: ['importReference', 201], profiles: ['profile', 201], draft: ['draft', 200],
    jobs: ['submit', 202], manual: ['manual', 201], exports: ['export', 201],
  };
  if (Object.hasOwn(event, path)) {
    const [method, status] = event[path];
    return json(response, status, await studio[method](id, await bodyOf(request)));
  }
  const review = /^revisions\/(revision-[a-f0-9-]{36})\/review$/.exec(path);
  if (review) return json(response, 201, await studio.review(id, review[1], await bodyOf(request)));
  return false;
}

async function proxyRegistry(endpoint, request, response, url) {
  if (!['GET', 'POST'].includes(request.method)) throw new StudioError(405, 'METHOD', 'Unsupported method.');
  const path = url.pathname.slice(4);
  if (!/^\/[a-z0-9/._-]+$/.test(path) || path.split('/').some((part) => part === '.' || part === '..')) {
    throw new StudioError(400, 'PATH', 'Invalid registry path.');
  }
  const body = request.method === 'POST' ? JSON.stringify(await bodyOf(request,
    path === '/packages/import' ? 66 * 1024 * 1024 : undefined)) : undefined;
  const headers = { 'Content-Type': 'application/json' };
  if (request.headers['idempotency-key']) headers['Idempotency-Key'] = request.headers['idempotency-key'];
  let result;
  try {
    result = await fetch(endpoint + '/authoring' + path,
      { method: request.method, headers, body, redirect: 'error', signal: AbortSignal.timeout(45_000) });
  } catch {
    throw new StudioError(503, 'REGISTRY_UNAVAILABLE', 'The local Ubuntu worker could not be reached.');
  }
  const type = result.headers.get('content-type') ?? 'application/octet-stream';
  const bytes = Buffer.from(await result.arrayBuffer());
  if (/^(image|audio|video)\//.test(type) && result.ok) return sendMedia(request, response, bytes, type);
  if (type === 'application/zip') response.setHeader('Content-Disposition', 'attachment; filename="asset-studio-package.zip"');
  response.writeHead(result.status, { 'Content-Type': type, 'Content-Length': bytes.length }).end(bytes);
}

export async function createStudioServer({ workspace, port = 4225, worker = new MockWorker(), registryUrl }) {
  const endpoint = registryUrl ? workerEndpoint(registryUrl) : undefined;
  let unlock = async () => {};
  if (!endpoint) {
    await mkdir(workspace, { recursive: true });
    const lockPath = join(workspace, '.studio.lock');
    let lock;
    try { lock = await open(lockPath, 'wx'); }
    catch (error) {
      if (error.code === 'EEXIST') throw new Error('This workspace already has a Studio session. Close it before opening a second one.');
      throw error;
    }
    await lock.writeFile(String(process.pid));
    unlock = async () => {
      await lock.close();
      await rm(lockPath, { force: true });
    };
  }
  let studio;
  const server = createServer(async (request, response) => {
    response.setHeader('Cache-Control', 'no-store');
    response.setHeader('X-Content-Type-Options', 'nosniff');
    response.setHeader('Referrer-Policy', 'no-referrer');
    response.setHeader('Content-Security-Policy', "default-src 'self'; img-src 'self' data:; media-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'");
    try {
      const hosts = ['127.0.0.1:' + server.address().port, 'localhost:' + server.address().port];
      if (!hosts.includes(request.headers.host) || (request.headers.origin && !hosts.map((host) => 'http://' + host).includes(request.headers.origin))) {
        throw new StudioError(403, 'LOCAL_ONLY', 'This Studio session accepts requests from its local address.');
      }
      const url = new URL(request.url, 'http://' + request.headers.host);
      if (url.pathname.startsWith('/api/')) {
        if (endpoint) await proxyRegistry(endpoint, request, response, url);
        else if (await api(studio, request, response, url) === false) throw new StudioError(404, 'NOT_FOUND', 'That Studio action was not found.');
      } else if (['GET', 'HEAD'].includes(request.method) && Object.hasOwn(assets, url.pathname)) {
        const [file, type] = assets[url.pathname];
        const bytes = await readFile(join(webRoot, file));
        response.writeHead(200, { 'Content-Type': type, 'Content-Length': bytes.length }).end(request.method === 'HEAD' ? undefined : bytes);
      } else {
        throw new StudioError(404, 'NOT_FOUND', 'That Studio page was not found.');
      }
    } catch (error) {
      if (response.headersSent || response.destroyed) return;
      if (error instanceof StudioError) json(response, error.status, { error: { code: error.code, message: error.message } });
      else {
        console.error('Studio request failed:', error.message);
        json(response, 500, { error: { code: 'STUDIO_ERROR', message: 'Studio could not finish this operation. Check that the local workspace is writable.' } });
      }
    }
  });
  try {
    if (!endpoint) studio = await new Studio(await new LocalStorage(workspace).open(), worker).open();
    await new Promise((accept, reject) => {
      server.once('error', reject);
      server.listen(port, '127.0.0.1', accept);
    });
  } catch (error) { await unlock(); throw error; }
  return {
    server, studio, url: 'http://127.0.0.1:' + server.address().port,
    async close() {
      await new Promise((accept) => server.close(accept));
      studio?.stopQueue();
      // Drain cancelled workers before releasing the single-writer lease.
      while (studio?.processing) await new Promise((accept) => setTimeout(accept, 20));
      await unlock();
    },
  };
}

async function main() {
  const options = { workspace: resolve('workspace'), port: 4225 };
  let openBrowser = false;
  for (let index = 2; index < process.argv.length; index++) {
    const key = process.argv[index];
    if (key === '--open') { openBrowser = true; continue; }
    const value = process.argv[++index];
    if (key === '--workspace' && value) options.workspace = resolve(value);
    else if (key === '--port' && /^\d+$/.test(value ?? '') && Number(value) >= 1024 && Number(value) <= 65535) options.port = Number(value);
    else if (key === '--worker-url' && value) options.worker = new UbuntuWorker(value);
    else if (key === '--registry-url' && value) options.registryUrl = value;
    else throw new Error('Use --workspace <folder>, --port <1024–65535>, --registry-url <loopback URL>, --worker-url <loopback URL>, or --open.');
  }
  const app = await createStudioServer(options);
  console.log('Asset Studio · ' + (options.registryUrl ? 'Unified registry' : options.worker ? 'Ubuntu worker bridge' : 'Mock worker') + ' · ' + app.url);
  if (!options.registryUrl) console.log('Local workspace · ' + options.workspace);
  if (openBrowser) {
    const launcher = { win32: 'explorer.exe', darwin: 'open', linux: 'xdg-open' }[process.platform];
    if (launcher) {
      const browser = spawn(launcher, [app.url], { detached: true, stdio: 'ignore', windowsHide: true });
      browser.once('error', () => console.log('Open the local address above in your browser.'));
      browser.unref();
    }
  }
  let stopping = false;
  const stop = async () => {
    if (stopping) return;
    stopping = true;
    await app.close();
  };
  process.once('SIGINT', stop);
  process.once('SIGTERM', stop);
}

if (process.argv[1] && import.meta.url === pathToFileURL(resolve(process.argv[1])).href) {
  main().catch((error) => { console.error(error.message); process.exitCode = 1; });
}
