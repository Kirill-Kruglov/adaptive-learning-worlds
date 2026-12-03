export async function prepareOffline() {
  if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return false;
  await navigator.serviceWorker.register(new URL('pond-worker.js', document.baseURI));
  const { active } = await navigator.serviceWorker.ready;
  const urls = performance.getEntriesByType('resource')
    .map((entry) => new URL(entry.name))
    .filter((url) => url.origin === location.origin && url.pathname.startsWith('/assets/'))
    .map((url) => url.href);
  urls.push(location.href);
  const channel = new MessageChannel();
  try {
    return await new Promise((resolve) => {
      const timeout = setTimeout(() => resolve(false), 5000);
      channel.port1.onmessage = ({ data }) => {
        clearTimeout(timeout);
        resolve(data === true);
      };
      active.postMessage([...new Set(urls)], [channel.port2]);
    });
  } finally {
    channel.port1.close();
  }
}
