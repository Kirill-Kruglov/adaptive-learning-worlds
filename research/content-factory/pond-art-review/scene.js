import { frog, maxRipples, world } from '../../../prototypes/living-world/src/state.js';
import { projectFrame } from '../../../prototypes/living-world/src/presentation.js';

export const dragonfly = { x: 757, y: 290 };
export const fish = { x: 496, y: 288 };
const frogFeet = frog.y + 18;
const viewNames = ['day', 'night', 'underwater', 'sprites', 'sprites-night'];
const palette = {
  a: { ring: '#fbffe7', shadow: '#36594b', jump: 41, roam: 31 },
  b: { ring: '#fff5ad', shadow: '#163954', jump: 57, roam: 47 },
};

export async function loadPack(id) {
  const embedded = globalThis.pondReviewFiles?.textures[id];
  const textures = await Promise.all(viewNames.map(async (view) => {
    const image = new Image();
    image.src = embedded?.[view] ?? new URL(`./assets/${id}/${view}.webp`, document.baseURI);
    await image.decode();
    return [view, image];
  }));
  return { id, ...Object.fromEntries(textures) };
}

export async function loadFrames() {
  if (globalThis.pondReviewFiles) return globalThis.pondReviewFiles.frames;
  const response = await fetch(new URL('./assets/manifest.json', document.baseURI));
  if (!response.ok) throw new Error('The asset manifest could not be loaded.');
  return (await response.json()).frames;
}

export function frogMotion(age, reduced, jump) {
  if (age >= 420 || reduced) return { name: 'frog-rest', lift: 0 };
  if (age < 86) return { name: 'frog-crouch', lift: 0 };
  if (age < 318) {
    const progress = (age - 86) / 232;
    return { name: 'frog-jump', lift: 8 + Math.sin(progress * Math.PI) * jump };
  }
  return { name: 'frog-land', lift: 0 };
}

export function paintPond(ctx, frames, pack, state, underwater, animalAt, now) {
  const colors = palette[pack.id];
  const view = underwater ? 'underwater' : state.night ? 'night' : 'day';
  const atlas = pack[view === 'night' ? 'sprites-night' : 'sprites'];
  const { frame, animating } = projectFrame(state, now);
  const effect = Math.max(0, now - animalAt) / 850;
  const active = effect < 1;
  const glide = active && !state.reduced ? Math.sin(effect * Math.PI) : 0;
  ctx.drawImage(pack[view], 0, 0, world.width, world.height);

  function draw(name, x, y, { scale = 1, flip = false, angle = 0, alpha = 1, flatten = 1 } = {}) {
    const { rect, anchor: [ax, ay] } = frames[name];
    const [, , w, h] = rect;
    ctx.save();
    ctx.translate(x, y);
    ctx.rotate(angle);
    ctx.scale(flip ? -scale : scale, scale * flatten);
    ctx.globalAlpha = alpha;
    ctx.drawImage(atlas, ...rect, -ax, -ay, w, h);
    ctx.restore();
  }

  function oval(x, y, rx, ry, color, alpha, outline = 0) {
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
    if (outline) {
      ctx.strokeStyle = color;
      ctx.lineWidth = outline;
      ctx.stroke();
    } else {
      ctx.fillStyle = color;
      ctx.fill();
    }
    ctx.restore();
  }

  if (underwater) {
    draw('plant', 163, 453, { scale: .56, flip: true, alpha: .60 });
    draw('plant', 756, 452, { scale: .52, alpha: .68 });
    if (active && state.reduced) oval(fish.x, fish.y, 74, 42, colors.ring, .75, 2);
    draw('fish', fish.x - glide * colors.roam * 1.8, fish.y - glide * 29, { angle: glide * .09 });
    draw('plant', 925, 538, { scale: 1.42, angle: glide * .035 });
    draw('plant', 53, 535, { scale: 1.22, flip: true });
    return { animating: active, pose: '' };
  }

  for (let index = 0; index < maxRipples; index++) {
    const ring = frame[`ring-${index}`];
    if (ring) {
      oval(ring.x, ring.y, 47 * ring.scale, 12 * ring.scale, colors.ring, ring.alpha, 2);
      oval(ring.x, ring.y, 32 * ring.scale, 8 * ring.scale, colors.ring, ring.alpha * .55, 1.5);
    }
  }
  draw('lily', 489, 311, { scale: .56, flip: true, angle: -.14, flatten: .7, alpha: .94 });
  draw('lily', 211, 365, { scale: .62, angle: .25, flatten: .6 });
  draw('lily', 783, 401, { scale: .66, flip: true, angle: .19, flatten: .64 });
  oval(frog.x, frogFeet + 15, 67, 17, colors.shadow, .24);
  draw('lily', frame.lily.x, frame.lily.y + 4, { flatten: .74 });
  draw('leaf', frame.leaf.x, frame.leaf.y, { scale: frame.leaf.scale, angle: .35, flatten: .72 });
  const pose = frogMotion(Math.max(0, now - state.frogAt), state.reduced, colors.jump);
  oval(frog.x, frogFeet + 1, 38 - pose.lift * .2, 6, colors.shadow, .31 - pose.lift * .003);
  if (frame['frog-glow']) oval(frog.x, frogFeet - 32, 58, 45, colors.ring, .8, 2);
  draw(pose.name, frog.x, frogFeet - pose.lift);
  if (active && state.reduced) oval(dragonfly.x, dragonfly.y, 53, 33, colors.ring, .75, 2);
  draw('dragonfly', dragonfly.x + glide * colors.roam, dragonfly.y - glide * 34, {
    scale: .81, angle: .14 - glide * .34,
  });
  draw('reeds', 948, 548, { scale: 1.54, angle: .07 + glide * .023 });
  draw('reeds', 22, 552, { scale: 1.81, flip: true, angle: -.14 });
  draw('reeds', 95, 553, { scale: 1.10, angle: -.28, alpha: .94 });
  return { animating: animating || active, pose: pose.name };
}
