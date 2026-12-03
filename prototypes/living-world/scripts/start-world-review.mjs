import { networkInterfaces } from 'node:os';
import { fileURLToPath } from 'node:url';
import { preview } from 'vite';
import { selectLanHost } from './lan-host.mjs';

const root = fileURLToPath(new URL('..', import.meta.url));
const port = 4322;
const hosts = ['127.0.0.1'];
if (process.env.POND_PREVIEW_HOST) {
  hosts.push(selectLanHost({ interfaces: networkInterfaces(), requested: process.env.POND_PREVIEW_HOST }));
}

const servers = [];
try {
  for (const host of hosts) {
    servers.push(await preview({
      root, build: { outDir: '.world-review/site' },
      preview: { host, port, strictPort: true },
    }));
    console.log(`Living Pond: http://${host}:${port}/`);
  }
} catch (error) {
  await Promise.all(servers.map((server) => server.close()));
  throw error;
}
