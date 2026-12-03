export const world = Object.freeze({ width: 960, height: 540, waterTop: 269 });
export const frog = Object.freeze({ x: 568, y: 315 });
export const leafStart = Object.freeze({ x: 312, y: 406 });
export const leafBounds = Object.freeze({ left: 88, right: 872, top: 389, bottom: 486 });
export const maxRipples = 4;

export function initialState(reduced = false) {
  return { night: false, muted: true, reduced, leaf: leafStart, drag: null, frogAt: -Infinity, ripples: [] };
}

export function scenePoint(clientX, clientY, rect) {
  return {
    x: (clientX - rect.left) * world.width / rect.width,
    y: (clientY - rect.top) * world.height / rect.height,
  };
}

const clamp = (value, min, max) => Math.min(max, Math.max(min, value));
const boundLeaf = ({ x, y }) => ({
  x: clamp(x, leafBounds.left, leafBounds.right),
  y: clamp(y, leafBounds.top, leafBounds.bottom),
});
const samePoint = (a, b) => a.x === b.x && a.y === b.y;
const observedPoint = ({ x, y }) => ({ x: Math.round(x), y: Math.round(y) });

function ripple(state, point, now, target = state.leaf, spread = 'wide') {
  return [...state.ripples, { ...point, at: now, target, spread }].slice(-maxRipples);
}

// Domain transitions return descriptions of observable actions and optional audio cues.
export function transition(state, action, now) {
  switch (action.type) {
    case 'tap-frog': {
      const at = { x: frog.x, y: frog.y + 10 };
      return {
        state: { ...state, frogAt: now, ripples: ripple(state, at, now) },
        observation: { action: 'tap', object_id: 'frog', payload: {} },
        cue: 'frog',
      };
    }
    case 'preview-ripple':
    case 'tap-water': {
      const nonPointer = action.input === 'non_pointer';
      // The default point is visual feedback for activation, not pointer evidence.
      const at = nonPointer ? { x: world.width / 2, y: 417 } : {
        x: clamp(action.x, 0, world.width), y: clamp(action.y, world.waterTop, world.height),
      };
      const spread = action.type === 'preview-ripple' && action.spread === 'short' ? 'short' : 'wide';
      const result = { state: { ...state, ripples: ripple(state, at, now, state.leaf, spread) }, cue: 'water' };
      if (action.type === 'preview-ripple') return result;
      return {
        ...result,
        observation: { action: 'tap', object_id: 'water', payload: nonPointer ? { input: action.input } : observedPoint(at) },
      };
    }
    case 'begin-drag':
      if (state.drag) return { state };
      return {
        state: { ...state, drag: { id: action.id, from: state.leaf, offset: {
          x: action.x - state.leaf.x, y: action.y - state.leaf.y,
        } } },
      };
    case 'move-drag': {
      if (state.drag?.id !== action.id) return { state };
      const { offset } = state.drag;
      return { state: { ...state, leaf: boundLeaf({ x: action.x - offset.x, y: action.y - offset.y }) } };
    }
    case 'cancel-drag':
      if (state.drag?.id !== action.id) return { state };
      return { state: { ...state, leaf: state.drag.from, drag: null } };
    case 'end-drag':
      if (state.drag?.id !== action.id) return { state };
      return finishMove({ ...state, drag: null }, state.drag.from, state.leaf, now);
    case 'nudge-leaf':
      if (state.drag) return { state };
      return finishMove(state, state.leaf, boundLeaf({ x: state.leaf.x + action.dx, y: state.leaf.y + action.dy }), now, 'keyboard');
    case 'toggle-light':
      return {
        state: { ...state, night: !state.night },
        observation: { action: 'toggle', object_id: 'light', payload: { value: state.night ? 'day' : 'night' } },
      };
    case 'toggle-sound':
      return {
        state: { ...state, muted: !state.muted },
        observation: { action: 'toggle', object_id: 'sound', payload: { enabled: state.muted } },
      };
    case 'set-reduced':
      if (state.reduced === action.enabled) return { state };
      return { state: { ...state, reduced: action.enabled } };
    default:
      throw new Error(`Unknown pond action: ${action.type}`);
  }
}

function finishMove(state, from, to, now, input) {
  if (samePoint(from, to)) return { state };
  const payload = { from: observedPoint(from), to: observedPoint(to) };
  if (input) payload.input = input;
  return {
    state: { ...state, leaf: to, ripples: ripple(state, to, now, null) },
    observation: { action: 'move', object_id: 'leaf', payload },
    cue: 'water',
  };
}

export function createRecorder(sessionId, capacity = 256) {
  let sequence = 0;
  const observations = [];
  return {
    append({ action, object_id, payload }) {
      sequence += 1;
      observations.push({
        schema_version: 1,
        event_id: `${sessionId}:${sequence}`,
        session_id: sessionId,
        sequence,
        experience_id: 'living-world.pond',
        experience_version: '0.1.0',
        action, object_id, payload,
        assistance: 'unknown',
      });
      if (observations.length > capacity) observations.shift();
    },
    export() {
      return {
        schema_version: 1,
        dropped_count: sequence - observations.length,
        observations: structuredClone(observations),
      };
    },
  };
}
