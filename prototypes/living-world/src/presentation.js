import { frog, maxRipples, world } from './state.js';
import { projectRipple } from './ripples.js';

export const layers = [
  'day', 'night',
  ...Array.from({ length: maxRipples }, (_, index) => `ring-${index}`),
  'lily', 'leaf', 'leaf-contact', 'frog', 'frog-glow',
];

const sprite = (x, y, scale = 1, alpha = 1) => ({ x, y, scale, alpha });

export function projectFrame(state, now) {
  const frogAge = Math.max(0, now - state.frogAt);
  const frogActive = frogAge < 420;
  const jump = frogActive && !state.reduced ? Math.sin(Math.PI * frogAge / 420) * 30 : 0;
  const frame = {
    [state.night ? 'night' : 'day']: sprite(world.width / 2, world.height / 2),
    lily: sprite(frog.x, frog.y + 24),
    leaf: sprite(state.leaf.x, state.leaf.y, state.drag ? 1.06 : 1),
    frog: sprite(frog.x, frog.y - jump),
  };
  if (frogActive && state.reduced) frame['frog-glow'] = sprite(frog.x, frog.y);
  let animating = frogActive;
  let leafContact = false;
  let leafLift = 0;
  state.ripples.forEach((ring, index) => {
    const ripple = projectRipple(ring, now, state.reduced);
    if (ripple.visible) {
      frame[`ring-${index}`] = sprite(ring.x, ring.y, ripple.scale, ripple.alpha);
      animating = true;
    }
    if (!state.drag && ripple.touching && ring.target.x === state.leaf.x && ring.target.y === state.leaf.y) {
      leafContact = true;
      leafLift = Math.max(leafLift, ripple.lift);
      animating = true;
    }
  });
  frame.leaf.y -= leafLift;
  if (leafContact) frame['leaf-contact'] = sprite(frame.leaf.x, frame.leaf.y);
  return { frame, animating };
}
