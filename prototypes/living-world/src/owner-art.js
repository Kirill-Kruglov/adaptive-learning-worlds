import { frog, maxRipples, world } from './state.js';

const root = new URL('assets/owner-review/', document.baseURI);
const textureNames = ['day', 'night', 'underwater', 'sprites', 'sprites-night'];
const thumbnailFrames = { frog: 'frog-rest', lily_pad: 'lily', leaf: 'leaf' };
let manifestRequest;

function loadManifest() {
  manifestRequest ??= fetch(new URL('manifest.json', root))
    .then((response) => {
      if (!response.ok) throw new Error('Owner art manifest is unavailable.');
      return response.json();
    })
    .catch((error) => {
      manifestRequest = undefined;
      throw error;
    });
  return manifestRequest;
}

function surface() {
  const canvas = document.createElement('canvas');
  canvas.width = world.width;
  canvas.height = world.height;
  return canvas;
}

function blit(ctx, atlas, frames, name, x, y, { scale = 1, mirror = false, angle = 0, flatten = 1 } = {}) {
  const { rect, anchor: [ax, ay] } = frames[name];
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  ctx.scale(mirror ? -scale : scale, scale * flatten);
  ctx.drawImage(atlas, ...rect, -ax, -ay, rect[2], rect[3]);
  ctx.restore();
}

function thumbnail(atlas, { rect }) {
  const canvas = document.createElement('canvas');
  canvas.width = rect[2];
  canvas.height = rect[3];
  canvas.getContext('2d').drawImage(atlas, ...rect, 0, 0, rect[2], rect[3]);
  return canvas.toDataURL();
}

function frogPose(age, reduced) {
  if (reduced || age >= 420) return 'frog-rest';
  if (age < 86) return 'frog-crouch';
  return age < 318 ? 'frog-jump' : 'frog-land';
}

export async function loadOwnerArt(id, cueImages) {
  if (id !== 'a' && id !== 'b') throw new Error('Unknown owner art pack.');
  const [{ frames }, images] = await Promise.all([
    loadManifest(),
    Promise.all(textureNames.map(async (name) => {
      const image = new Image();
      image.src = new URL(id + '/' + name + '.webp', root).href;
      await image.decode();
      return [name, image];
    })).then(Object.fromEntries),
  ]);
  const thumbnails = Object.fromEntries(Object.entries(thumbnailFrames).map(
    ([kind, name]) => [kind, thumbnail(images.sprites, frames[name])],
  ));

  const canvas = surface();
  const ctx = canvas.getContext('2d', { alpha: false });
  const underwater = surface();
  const underwaterCtx = underwater.getContext('2d', { alpha: false });
  underwater.setAttribute('role', 'img');
  underwater.setAttribute('aria-label', 'Underwater illustration with a fish and aquatic plants');
  underwaterCtx.drawImage(images.underwater, 0, 0);
  blit(underwaterCtx, images.sprites, frames, 'plant', 163, 453, { scale: .56, mirror: true });
  blit(underwaterCtx, images.sprites, frames, 'fish', 496, 288);
  blit(underwaterCtx, images.sprites, frames, 'plant', 925, 538, { scale: 1.42 });
  blit(underwaterCtx, images.sprites, frames, 'plant', 53, 535, { scale: 1.22, mirror: true });

  function cue(name, item) {
    if (!item) return;
    const image = cueImages[name];
    const width = image.width * item.scale;
    const height = image.height * item.scale;
    ctx.globalAlpha = item.alpha;
    ctx.drawImage(image, item.x - width / 2, item.y - height / 2, width, height);
    ctx.globalAlpha = 1;
  }

  return {
    canvas, underwater, thumbnails,
    draw(frame, state, now) {
      const night = Boolean(frame.night);
      const atlas = images[night ? 'sprites-night' : 'sprites'];
      const drawSprite = (name, x, y, options) => blit(ctx, atlas, frames, name, x, y, options);
      ctx.drawImage(images[night ? 'night' : 'day'], 0, 0);
      for (let i = 0; i < maxRipples; i++) cue('ring', frame['ring-' + i]);
      drawSprite('lily', 489, 311, { scale: .56, mirror: true, angle: -.14, flatten: .7 });
      drawSprite('lily', 211, 365, { scale: .62, angle: .25, flatten: .6 });
      drawSprite('lily', 783, 401, { scale: .66, mirror: true, angle: .19, flatten: .64 });
      drawSprite('lily', frame.lily.x, frame.lily.y + 4, { flatten: .74 });
      drawSprite('leaf', frame.leaf.x, frame.leaf.y, { scale: frame.leaf.scale, angle: .35, flatten: .72 });
      cue('leaf-contact', frame['leaf-contact']);
      drawSprite(frogPose(Math.max(0, now - state.frogAt), state.reduced), frog.x, frame.frog.y + 18);
      cue('frog-glow', frame['frog-glow']);
      drawSprite('dragonfly', 757, 290, { scale: .81, angle: .14 });
      drawSprite('reeds', 948, 548, { scale: 1.54, angle: .07 });
      drawSprite('reeds', 22, 552, { scale: 1.81, mirror: true, angle: -.14 });
      drawSprite('reeds', 95, 553, { scale: 1.10, angle: -.28 });
    },
  };
}
