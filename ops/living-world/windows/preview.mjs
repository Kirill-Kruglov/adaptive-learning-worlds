import { readFile } from 'node:fs/promises';
import { BlockList } from 'node:net';
import { join } from 'node:path';
import { pathToFileURL } from 'node:url';

const { root, revision, settings } = JSON.parse(await readFile(process.argv[2], 'utf8'));
const vite = await import(pathToFileURL(join(root, 'node_modules/vite/dist/node/index.js')));
const { lanAddress, prefix, port, tlsCertificate, tlsKey } = settings;
const servers = [];

function lanScope() {
  const subnet = new BlockList();
  subnet.addSubnet(lanAddress, prefix, 'ipv4');
  return {
    name: 'living-world-lan-scope',
    configurePreviewServer(server) {
      server.middlewares.use((request, response, next) => {
        const client = request.socket.remoteAddress;
        const host = request.headers.host;
        if (!client || !subnet.check(client, 'ipv4') || (host !== lanAddress && host !== lanAddress + ':' + port)) {
          response.writeHead(403).end('This preview is available only on its configured local network.');
          return;
        }
        next();
      });
    },
  };
}

async function listen(host, https, plugins) {
  const server = await vite.preview({
    root,
    configFile: false,
    plugins,
    preview: { host, port, https, strictPort: true, headers: { 'X-Living-World-Revision': revision } },
  });
  servers.push(server);
}

try {
  // Start the desktop readiness endpoint after the optional LAN bind succeeds.
  if (lanAddress) {
    const https = tlsCertificate
      ? { cert: await readFile(tlsCertificate), key: await readFile(tlsKey) }
      : undefined;
    await listen(lanAddress, https, [lanScope()]);
  }
  await listen('127.0.0.1');
} catch (error) {
  console.error(error);
  await Promise.all(servers.map((server) => server.close()));
  process.exitCode = 1;
}
