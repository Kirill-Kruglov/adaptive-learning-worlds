import { execFileSync } from 'node:child_process';
import { networkInterfaces } from 'node:os';
import { build, preview } from 'vite';
import { selectLanHost } from './lan-host.mjs';
import { buildOwnerReview, ownerBuild } from './build-owner-review.mjs';

const ownerSource = process.env.POND_OWNER_PACK_SOURCE;
const port = ownerSource ? 4318 : 4173;

function linuxDefaultInterface() {
  try {
    const routes = JSON.parse(execFileSync(
      'ip', ['-json', '-4', 'route', 'show', 'default'],
      { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] },
    ));
    return routes
      .filter(({ dev }) => dev)
      .sort((left, right) => (left.metric ?? 0) - (right.metric ?? 0))[0]?.dev;
  } catch {
    return undefined;
  }
}

const lanHost = selectLanHost({
  interfaces: networkInterfaces(),
  requested: process.env.POND_PREVIEW_HOST,
  defaultInterface: linuxDefaultInterface(),
});
const servers = [];

async function closeServers() {
  await Promise.all(servers.map(({ httpServer }) => new Promise((resolve, reject) => {
    httpServer.close((error) => error ? reject(error) : resolve());
  })));
}

try {
  if (ownerSource) await buildOwnerReview(ownerSource);
  else await build({ clearScreen: false });
  for (const host of ['127.0.0.1', lanHost]) {
    servers.push(await preview({
      clearScreen: false,
      build: ownerSource ? ownerBuild : undefined,
      preview: { host, port, strictPort: true },
    }));
  }
  console.log(`Desktop: http://127.0.0.1:${port}/`);
  console.log(`Trusted LAN: http://${lanHost}:${port}/`);
} catch (error) {
  await closeServers();
  throw error;
}

let stopping = false;
async function stop() {
  if (stopping) return;
  stopping = true;
  await closeServers();
  process.exit(0);
}

process.once('SIGINT', () => { void stop(); });
process.once('SIGTERM', () => { void stop(); });
