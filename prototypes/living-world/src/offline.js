export async function prepareOffline() {
  if (!import.meta.env.PROD || !('serviceWorker' in navigator)) return false;
  await navigator.serviceWorker.register(new URL('pond-worker.js', document.baseURI));
  const { active } = await navigator.serviceWorker.ready;
  const entry = document.querySelector('script[type="module"][src]').src;
  const assets = performance.getEntriesByType('resource')
    .map((entry) => new URL(entry.name))
    .filter((url) => url.origin === location.origin && url.pathname.startsWith('/assets/'))
    .map((url) => url.href);
  const channel = new MessageChannel();
  try {
    return await new Promise((resolve) => {
      const timeout = setTimeout(() => resolve(false), 5000);
      channel.port1.onmessage = ({ data }) => {
        clearTimeout(timeout);
        resolve(data === true);
      };
      active.postMessage({ page: location.href, entry, assets: [...new Set([entry, ...assets])] }, [channel.port2]);
    });
  } finally {
    channel.port1.close();
  }
}
