import { frog, maxRipples, world } from './state.js';

export const layers = [
  'day', 'night',
  ...Array.from({ length: maxRipples }, (_, index) => `ring-${index}`),
  'lily', 'leaf', 'frog', 'frog-glow',
];

const sprite = (x, y, scale = 1, alpha = 1) => ({ x, y, scale, alpha });

export function projectFrame(state, now) {
  const frogAge = Math.max(0, now - state.frogAt);
  const frogActive = frogAge < 420;
  const jump = frogActive && !state.reduced ? Math.sin(Math.PI * frogAge / 420) * 30 : 0;
  const rippleDuration = state.reduced ? 360 : 730;
  const frame = {
    [state.night ? 'night' : 'day']: sprite(world.width / 2, world.height / 2),
    lily: sprite(frog.x, frog.y + 24),
    leaf: sprite(state.leaf.x, state.leaf.y, state.drag ? 1.06 : 1),
    frog: sprite(frog.x, frog.y - jump),
  };
  if (frogActive && state.reduced) frame['frog-glow'] = sprite(frog.x, frog.y);
  let animating = frogActive;
  state.ripples.forEach((ring, index) => {
    const age = Math.max(0, now - ring.at);
    if (age >= rippleDuration) return;
    const progress = age / rippleDuration;
    frame[`ring-${index}`] = sprite(
      ring.x, ring.y, state.reduced ? 1.18 : 0.35 + 1.45 * progress,
      state.reduced ? 0.87 : 1 - progress,
    );
    animating = true;
  });
  return { frame, animating };
}
