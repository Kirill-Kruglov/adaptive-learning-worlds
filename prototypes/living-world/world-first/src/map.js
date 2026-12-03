export const map = Object.freeze({ width: 2400, height: 1460 });
export const leafBounds = Object.freeze({ left: 943, right: 1317, top: 686, bottom: 865 });
export const leafStart = Object.freeze({ x: 1069, y: 786 });

export const places = Object.freeze({
  garden: { label: 'Garden', x: 433, y: 697 },
  pond: { label: 'Pond', x: 1120, y: 733 },
  grove: { label: 'Bird grove', x: 1860, y: 760 },
  workshop: { label: 'Workshop', x: 1742, y: 1135 },
});

export const tokens = Object.freeze([
  { id: 'garden.token.leaf-1', mark: 'leaf', x: 337, y: 686 },
  { id: 'garden.token.wave-1', mark: 'wave', x: 458, y: 616 },
  { id: 'garden.token.leaf-2', mark: 'leaf', x: 531, y: 759 },
  { id: 'garden.token.wave-2', mark: 'wave', x: 420, y: 803 },
]);
export const tokenById = new Map(tokens.map((token) => [token.id, token]));
export const objects = Object.freeze([
  { id: 'leaf', kind: 'leaf', label: 'Move floating leaf' },
  { id: 'pond.research', kind: 'portal', activity: 'pond', label: 'Look in the pond', x: 1193, y: 620 },
  { id: 'grove.nest', kind: 'portal', activity: 'bird', label: 'Visit the bird nest', x: 1863, y: 767 },
  { id: 'workshop.circuit', kind: 'portal', activity: 'circuit', label: 'Open the workshop', x: 1738, y: 1129 },
]);

export const clamp = (value, min, max) => Math.max(min, Math.min(max, value));
export const boundLeaf = ({ x, y }) => ({
  x: clamp(x, leafBounds.left, leafBounds.right),
  y: clamp(y, leafBounds.top, leafBounds.bottom),
});
