const kinds = ['frog', 'lily_pad', 'stone'];
export const objects = Object.freeze(kinds);
const limit = 10;

export const starters = Object.freeze({
  ab: Object.freeze(['frog', 'lily_pad', 'frog', 'lily_pad']),
  abb: Object.freeze(['frog', 'lily_pad', 'lily_pad', 'frog', 'lily_pad']),
  aab: Object.freeze(['frog', 'frog', 'lily_pad', 'frog']),
  abc: Object.freeze(['frog', 'lily_pad', 'stone', 'frog', 'lily_pad']),
});

export const starterUnits = Object.freeze({
  ab: Object.freeze(['frog', 'lily_pad']),
  abb: Object.freeze(['frog', 'lily_pad', 'lily_pad']),
  aab: Object.freeze(['frog', 'frog', 'lily_pad']),
  abc: Object.freeze(['frog', 'lily_pad', 'stone']),
});

export const sortObjects = Object.freeze([
  { id: 'frog-small', kind: 'frog', size: 'small' },
  { id: 'stone-large', kind: 'stone', size: 'large' },
  { id: 'lily-small', kind: 'lily_pad', size: 'small' },
  { id: 'frog-large', kind: 'frog', size: 'large' },
  { id: 'lily-large', kind: 'lily_pad', size: 'large' },
  { id: 'stone-small', kind: 'stone', size: 'small' },
].map(Object.freeze));
export const baskets = Object.freeze(['left', 'middle', 'right']);

export const distances = Object.freeze({ near: 32, far: 86, outside: 150 });
export function rippleSource(leaf, width, choice) {
  const offset = distances[choice];
  return { x: leaf.x + (leaf.x > width / 2 ? -offset : offset), y: leaf.y };
}

export function initialActivities() {
  return { starter: 'ab', extension: [], creation: [], selected: null, locations: {}, distance: null };
}

export function rowFor(state, mode) {
  return mode === 'extend' ? [...starters[state.starter], ...state.extension] : state.creation;
}

export function rowHasRoom(state, mode) {
  return rowFor(state, mode).length < limit;
}

// The tray records arrangements for the current page only. It has no answer key or export.
export function changeActivity(state, action) {
  switch (action.type) {
    case 'starter':
      return Object.hasOwn(starters, action.key) && action.key !== state.starter
        ? { ...state, starter: action.key, extension: [] } : state;
    case 'add':
    case 'undo':
    case 'clear-row': {
      if (!['extend', 'create'].includes(action.mode)) return state;
      const key = action.mode === 'extend' ? 'extension' : 'creation';
      if (action.type === 'add') {
        return objects.includes(action.kind) && rowHasRoom(state, action.mode)
          ? { ...state, [key]: [...state[key], action.kind] } : state;
      }
      if (!state[key].length) return state;
      return { ...state, [key]: action.type === 'undo' ? state[key].slice(0, -1) : [] };
    }
    case 'select':
      return sortObjects.some(({ id }) => id === action.id)
        ? { ...state, selected: state.selected === action.id ? null : action.id } : state;
    case 'place':
      return state.selected && (action.basket === 'tray' || baskets.includes(action.basket))
        ? { ...state, locations: { ...state.locations, [state.selected]: action.basket }, selected: null }
        : state;
    case 'clear-sort':
      return { ...state, selected: null, locations: {} };
    case 'ripple':
      return Object.hasOwn(distances, action.distance) ? { ...state, distance: action.distance } : state;
    default:
      return state;
  }
}
