import { execFileSync } from 'node:child_process';
import { BlockList } from 'node:net';
import { networkInterfaces } from 'node:os';
import { build, preview } from 'vite';
import { isPrivateIPv4, selectLanHost, selectPreviewPort } from './lan-host.mjs';

const port = selectPreviewPort(process.env.POND_PREVIEW_PORT);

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

const interfaces = networkInterfaces();
const lanHost = selectLanHost({
  interfaces,
  requested: process.env.POND_PREVIEW_HOST,
  defaultInterface: linuxDefaultInterface(),
});
const cidr = Object.values(interfaces).flat().find((entry) => entry.address === lanHost)?.cidr;
if (!cidr) throw new Error('Could not identify the private LAN subnet for ' + lanHost + '.');
const subnet = new BlockList();
const [address, prefix] = cidr.split('/');
subnet.addSubnet(address, Number(prefix), 'ipv4');

const localPeersOnly = {
  name: 'pond-preview-lan-scope',
  configurePreviewServer(server) {
    server.middlewares.use((request, response, next) => {
      const peer = request.socket.remoteAddress;
      const host = request.headers.host;
      if (!peer || !isPrivateIPv4(peer) || !subnet.check(peer, 'ipv4') || ![lanHost, lanHost + ':' + port].includes(host)) {
        response.writeHead(403).end('This preview is available only on its configured local network.');
        return;
      }
      next();
    });
  },
};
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
      plugins: host === lanHost ? [localPeersOnly] : [],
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
