import { boundLeaf, leafStart, tokenById } from './map.js';
import { changePond, makePond } from './activities/pond.js';

export const slots = Object.freeze(['leaf-a', 'leaf-b', 'wave-a', 'wave-b']);
export const slotMark = (slot) => slot.split('-')[0];

export const makeWorld = () => ({
  inventory: [],
  leaf: { ...leafStart },
  bird: { instance: 1, placements: {} },
  circuit: { pieces: [null, null, null], switchOn: false },
  pond: makePond(),
});

export function tokenAvailable(world, id) {
  return tokenById.has(id) && !world.inventory.includes(id) && !Object.values(world.bird.placements).includes(id);
}

export function nestReady(world) {
  return slots.every((slot) => tokenById.get(world.bird.placements[slot])?.mark === slotMark(slot));
}

export function lampLit(world) {
  return world.circuit.switchOn && world.circuit.pieces.every((piece) => piece === 'link');
}

export function changeWorld(world, action) {
  switch (action.type) {
    case 'collect':
      return tokenAvailable(world, action.id) ? { ...world, inventory: [...world.inventory, action.id] } : world;
    case 'move-leaf':
      return { ...world, leaf: boundLeaf(action.point) };
    case 'place-token': {
      if (!world.inventory.includes(action.id) || !slots.includes(action.slot) || world.bird.placements[action.slot]) return world;
      const placements = { ...world.bird.placements, [action.slot]: action.id };
      return { ...world, inventory: world.inventory.filter((id) => id !== action.id), bird: { ...world.bird, placements } };
    }
    case 'take-token': {
      const id = world.bird.placements[action.slot];
      if (!id || !slots.includes(action.slot)) return world;
      const placements = { ...world.bird.placements };
      delete placements[action.slot];
      return { ...world, inventory: [...world.inventory, id], bird: { ...world.bird, placements } };
    }
    case 'new-nest':
      return { ...world, bird: { instance: world.bird.instance + 1, placements: {} } };
    case 'circuit-piece': {
      if (!Number.isInteger(action.index) || action.index < 0 || action.index >= world.circuit.pieces.length) return world;
      const pieces = world.circuit.pieces.slice();
      const kinds = [null, 'link', 'gap'];
      pieces[action.index] = kinds[(kinds.indexOf(pieces[action.index]) + 1) % kinds.length];
      return { ...world, circuit: { ...world.circuit, pieces } };
    }
    case 'circuit-switch':
      return { ...world, circuit: { ...world.circuit, switchOn: !world.circuit.switchOn } };
    case 'circuit-clear':
      return { ...world, circuit: makeWorld().circuit };
    case 'pond': {
      const pond = changePond(world.pond, action.action);
      return pond === world.pond ? world : { ...world, pond };
    }
    default:
      return world;
  }
}
