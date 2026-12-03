import { execFileSync } from 'node:child_process';
import { networkInterfaces } from 'node:os';
import { build, preview } from 'vite';

const port = 4173;

function isPrivateIPv4(address) {
  const octets = address.split('.').map(Number);
  if (octets.length !== 4 || octets.some((part) => !Number.isInteger(part) || part < 0 || part > 255)) {
    return false;
  }
  return octets[0] === 10
    || (octets[0] === 172 && octets[1] >= 16 && octets[1] <= 31)
    || (octets[0] === 192 && octets[1] === 168);
}

function privateAddressesByInterface() {
  return Object.entries(networkInterfaces()).flatMap(([name, addresses]) =>
    (addresses ?? [])
      .filter(({ address, family, internal }) => family === 'IPv4' && !internal && isPrivateIPv4(address))
      .map(({ address }) => ({ name, address })));
}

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

function selectLanHost() {
  const candidates = privateAddressesByInterface();
  const requested = process.env.POND_PREVIEW_HOST;
  if (requested) {
    if (!isPrivateIPv4(requested) || !candidates.some(({ address }) => address === requested)) {
      throw new Error('POND_PREVIEW_HOST must be an assigned RFC1918 IPv4 address; wildcard and public binds are refused.');
    }
    return requested;
  }

  const defaultInterface = linuxDefaultInterface();
  const routed = candidates.filter(({ name }) => name === defaultInterface);
  if (routed.length === 1) return routed[0].address;
  if (candidates.length === 1) return candidates[0].address;

  throw new Error('Could not select one private LAN address. Set POND_PREVIEW_HOST to an assigned RFC1918 IPv4 address.');
}

const lanHost = selectLanHost();
const servers = [];

async function closeServers() {
  await Promise.all(servers.map(({ httpServer }) => new Promise((resolve, reject) => {
    httpServer.close((error) => error ? reject(error) : resolve());
  })));
}

try {
  await build({ clearScreen: false });
  for (const host of ['127.0.0.1', lanHost]) {
    servers.push(await preview({
      clearScreen: false,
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
