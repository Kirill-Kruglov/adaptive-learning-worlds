import { bounds } from './camera.js';

export async function loadPack() {
  const reference = document.querySelector('meta[name="world-art-pack"]')?.content;
  if (!reference) return null;
  const url = new URL(reference, document.baseURI);
  const response = await fetch(url);
  if (!response.ok) throw new Error('The local art manifest could not load.');
  const data = await response.json();
  if (data.version !== 1 || data.bounds?.[0] !== bounds.width || data.bounds?.[1] !== bounds.height) {
    throw new Error('The local art pack uses a different map contract.');
  }
  const entries = await Promise.all(Object.entries(data.files).map(async ([file, info]) => {
    const image = new Image();
    image.src = new URL(file, url).href;
    await image.decode();
    if (image.naturalWidth !== info.width || image.naturalHeight !== info.height) {
      throw new Error(`Unexpected dimensions for ${file}.`);
    }
    return [file, image];
  }));
  const images = Object.fromEntries(entries);
  return {
    id: data.packId,
    layers: data.layers.map(({ file, id, rect }) => ({ id, image: images[file], rect })),
    sprite(kind, pose) {
      const frames = data.sprites[kind];
      const frame = frames?.[pose] ?? frames?.idle;
      return frame && { image: images[frame.file], pivot: frame.pivot, idleWidth: images[frames.idle.file].width };
    },
  };
}
