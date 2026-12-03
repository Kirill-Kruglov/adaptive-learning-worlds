import { bounds, toScreen } from './camera.js';
import { objects, orderByAnchor, shoreReeds } from './places.js';
import { ellipse, paintPlaceholder, paintProp } from './placeholder.js';
import { lampIsLit } from './workshop.js';

const companion = { id: 'grove.companion', kind: 'bird', x: 1494, y: 976, width: 49 };
const drawables = [...objects, ...shoreReeds, companion].sort(orderByAnchor);
const widths = { shrub: 169, basket: 93, chime: 114, bird: 74, magnifier: 68, lantern: 79, waveToken: 61, leafToken: 64 };
const glints = [
  [310, 640, 37], [393, 713, 25], [485, 579, 54], [578, 489, 31],
  [711, 599, 42], [804, 726, 35], [530, 824, 60], [666, 890, 43],
  [392, 918, 52], [715, 986, 29], [269, 765, 45], [570, 1005, 22],
];

function sprite(ctx, frame, width) {
  const scale = width / frame.idleWidth;
  const { image, pivot } = frame;
  ctx.drawImage(image, -pivot[0] * scale, -pivot[1] * scale, image.width * scale, image.height * scale);
}

function stillOrProgress(effect, now, reduced) {
  if (!effect) return 1;
  return reduced ? Math.min(1, (now - effect.at) / 1150) : Math.min(1, (now - effect.at) / 900);
}

export function createRenderer(canvas) {
  const ctx = canvas.getContext('2d', { alpha: false });
  if (!ctx) throw new Error('A 2D canvas is required to open the world.');
  let placeholder;
  let dpr = 1;

  function resize(viewport) {
    dpr = Math.min(devicePixelRatio || 1, 2, Math.sqrt(2_500_000 / (viewport.width * viewport.height)));
    canvas.width = Math.max(1, Math.round(viewport.width * dpr));
    canvas.height = Math.max(1, Math.round(viewport.height * dpr));
  }

  function draw({ viewport, camera, pack, trail, circuit, reduced, effect, ripples }, now) {
    const offset = toScreen(camera, viewport, { x: 0, y: 0 });
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.fillStyle = '#254734';
    ctx.fillRect(0, 0, canvas.width, canvas.height);
    const scale = camera.zoom * dpr;
    ctx.setTransform(scale, 0, 0, scale, offset.x * dpr, offset.y * dpr);
    if (pack) {
      for (const { image, rect } of pack.layers) ctx.drawImage(image, ...rect);
    } else {
      placeholder ??= paintPlaceholder();
      ctx.drawImage(placeholder, 0, 0, bounds.width, bounds.height);
    }

    const moment = reduced ? 0 : now / 1000;
    ctx.lineCap = 'round';
    ctx.lineWidth = 2;
    glints.forEach(([x, y, width], i) => {
      const wave = Math.sin(moment * 1.55 + i * 2);
      ctx.strokeStyle = `rgba(206,245,211,${.15 + .13 * wave})`;
      ctx.beginPath();
      ctx.moveTo(x + wave * 11, y);
      ctx.quadraticCurveTo(x + width / 2, y - 3, x + width + wave * 4, y);
      ctx.stroke();
    });

    for (const ring of ripples) {
      const life = (now - ring.at) / 1000;
      if (life < 0 || life >= 1) continue;
      const scale = reduced ? 1 : life;
      ctx.beginPath();
      ctx.ellipse(ring.x, ring.y, 16 + scale * 51, 6 + scale * 18, 0, 0, Math.PI * 2);
      ctx.strokeStyle = `rgba(217,249,207,${reduced ? .65 : (1 - life) * .83})`;
      ctx.stroke();
    }

    const progress = stillOrProgress(effect, now, reduced);
    for (const entry of drawables) {
      const { id, x, y, kind } = entry;
      if (kind === 'leafToken' && trail.leaf !== 'source') continue;
      if (kind === 'waveToken' && trail.wave !== 'source') continue;
      let pose = 'idle';
      let jump = 0;
      if (kind === 'shrub' && trail.berry !== 'source') pose = 'picked';
      if (id === 'grove.bird' && progress < 1) {
        pose = effect.type === 'wave' ? 'hop' : 'look';
        jump = pose === 'hop' && !reduced ? Math.sin(progress * Math.PI) * 32 : 0;
      }
      if (entry === companion && moment % 4.2 > 3.3) pose = 'look';
      const width = entry.width ?? widths[kind];
      if (kind !== 'reeds') ellipse(ctx, x + 6, y + 1, width * .33, width * .075, '#15392e51');
      ctx.save();
      ctx.translate(x, y - jump);
      if (kind === 'reeds') ctx.rotate(Math.sin(moment * 1.7 + x / 200) * .045);
      if (entry === companion) {
        ctx.scale(-1, 1);
        ctx.globalAlpha = .91;
      }
      const frame = pack?.sprite(kind, pose);
      if (frame) {
        sprite(ctx, frame, width);
      } else {
        ctx.scale(width / 90, width / 90);
        if (kind === 'bird' && pose !== 'idle') ctx.rotate(pose === 'hop' ? -.13 : .11);
        paintProp(ctx, kind, pose);
        ctx.scale(90 / width, 90 / width);
      }

      if (id === 'garden.basket' && trail.berry === 'placed') {
        for (const [dx, dy] of [[-13, -26], [-3, -30], [9, -27], [17, -33]]) {
          ellipse(ctx, dx, dy, 6, 5, '#cb6260');
          ellipse(ctx, dx - 1, dy - 2, 2.3, 1.5, '#ffac89');
        }
      }
      if (id === 'grove.nest') paintChime(ctx, trail, progress, effect, reduced);
      if (id === 'workshop.circuit' && lampIsLit(circuit)) {
        const glow = ctx.createRadialGradient(0, -39, 0, 0, -39, 88);
        glow.addColorStop(0, '#ffeb958f');
        glow.addColorStop(1, '#fff8bd00');
        ellipse(ctx, 0, -39, 88, 88, glow);
      }
      ctx.restore();
    }
  }

  return { draw, resize };
}

function paintChime(ctx, trail, progress, effect, reduced) {
  if (trail.leaf === 'placed') ellipse(ctx, -18, -66, 8, 6, '#ffdb7a');
  if (trail.wave === 'placed') ellipse(ctx, 9, -66, 8, 6, '#81d3cb');
  if (progress >= 1 || effect.type === 'look') return;
  const color = effect.type === 'leaf' ? '#fff0a3' : '#a7ecde';
  for (let ring = 0; ring < (effect.type === 'leaf' ? 1 : 2); ring++) {
    ctx.beginPath();
    ctx.ellipse(0, -112, 35 + ring * 18 + (reduced ? 17 : progress * 60),
      21 + ring * 10 + (reduced ? 5 : progress * 25), 0, 0, Math.PI * 2);
    ctx.globalAlpha = reduced ? .86 : (1 - progress) * .95;
    ctx.lineWidth = 3;
    ctx.strokeStyle = color;
    ctx.stroke();
  }
  ctx.globalAlpha = 1;
}
