export const places = Object.freeze([
  { id: 'pond', label: 'Pond', icon: 'water', x: 754, y: 720 },
  { id: 'garden', label: 'Garden', icon: 'sprout', x: 1510, y: 510 },
  { id: 'grove', label: 'Bird grove', icon: 'bird', x: 1270, y: 970 },
  { id: 'workshop', label: 'Workshop', icon: 'lantern', x: 2020, y: 1000 },
]);

function object(id, place, kind, label, x, y, width, height, pinY, icon) {
  return { id, place, kind, label, x, y, pinY, icon,
    hit: { left: x - width / 2, top: y - height, right: x + width / 2, bottom: y + 14 } };
}

export const objects = Object.freeze([
  object('garden.berries', 'garden', 'shrub', 'Pick berries', 1311, 400, 166, 138, -133, 'berries'),
  object('garden.basket', 'garden', 'basket', 'Garden basket', 1576, 431, 114, 98, -96, 'basket'),
  object('garden.token.leaf', 'garden', 'leafToken', 'Pick up paper leaf', 1578, 639, 96, 73, -78, 'leaf'),
  object('garden.token.wave', 'garden', 'waveToken', 'Pick up paper wave', 1730, 648, 96, 73, -36, 'wave'),
  object('grove.nest', 'grove', 'chime', 'Toy chime', 1264, 1087, 145, 176, -188, 'music'),
  object('grove.bird', 'grove', 'bird', 'Watch bird', 1396, 1044, 88, 91, -64, 'bird'),
  object('pond.research', 'pond', 'magnifier', 'Look closer', 949, 891, 120, 93, -99, 'search'),
  object('workshop.circuit', 'workshop', 'lantern', 'Lantern bench', 2050, 1070, 140, 136, -142, 'lantern'),
]);

export const orderByAnchor = (left, right) => left.y - right.y || left.id.localeCompare(right.id);
const hitOrder = objects.toSorted(orderByAnchor).reverse();

export function pick({ x, y }) {
  return hitOrder.find(({ hit }) => x >= hit.left && x <= hit.right && y >= hit.top && y <= hit.bottom);
}

export const shoreReeds = Object.freeze([
  { id: 'shore.north', kind: 'reeds', x: 336, y: 483, width: 120 },
  { id: 'shore.west', kind: 'reeds', x: 241, y: 808, width: 92 },
  { id: 'shore.south', kind: 'reeds', x: 478, y: 1095, width: 138 },
]);
