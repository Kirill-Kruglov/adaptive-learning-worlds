import { bounds } from './camera.js';

export const waterPath = 'M130 760Q145 640 280 565Q302 454 407 418Q501 369 610 445Q740 414 846 550Q810 645 876 690Q1006 715 1010 847Q1014 964 894 1039Q744 1144 523 1096Q374 1112 280 985Q153 956 130 760Z';

function fill(ctx, color, shape) {
  ctx.fillStyle = color;
  ctx.fill(new Path2D(shape));
}

export function ellipse(ctx, x, y, rx, ry, color) {
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  ctx.fillStyle = color;
  ctx.fill();
}

function line(ctx, color, width, shape) {
  ctx.strokeStyle = color;
  ctx.lineWidth = width;
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';
  ctx.stroke(new Path2D(shape));
}

export function paintPlaceholder() {
  const image = document.createElement('canvas');
  image.width = bounds.width;
  image.height = bounds.height;
  const ctx = image.getContext('2d');
  const grass = ctx.createLinearGradient(0, 0, 1400, 1460);
  grass.addColorStop(0, '#7a9c59');
  grass.addColorStop(.6, '#a3ad58');
  grass.addColorStop(1, '#6a874a');
  ctx.fillStyle = grass;
  ctx.fillRect(0, 0, bounds.width, bounds.height);
  let seed = 22;
  const rand = () => (seed = (1664525 * seed + 1013904223) >>> 0) / 2 ** 32;
  for (let i = 0; i < 3800; i++) {
    ellipse(ctx, rand() * bounds.width, rand() * bounds.height, 1 + rand() * 5, 1 + rand() * 2,
      ['#d5cb7c55', '#faf4b755', '#435d3155'][i % 3]);
  }

  const trail = 'M280 957Q289 1175 604 1205Q880 1246 957 953Q1006 840 1194 811Q1344 777 1428 541Q1510 306 1730 270M1194 811Q1509 746 1635 966Q1736 1117 1980 1110';
  line(ctx, '#7a8846', 84, trail);
  line(ctx, '#baa973', 69, trail);
  line(ctx, '#e3c78b', 50, trail);

  const water = ctx.createLinearGradient(190, 360, 920, 960);
  water.addColorStop(0, '#215b52');
  water.addColorStop(.7, '#2d8a7f');
  water.addColorStop(1, '#79ad90');
  line(ctx, '#bcb28b', 30, waterPath);
  line(ctx, '#405d44', 14, waterPath);
  fill(ctx, water, waterPath);
  for (const [x, y] of [[463, 564], [771, 762], [417, 937], [366, 573], [715, 748]]) {
    ellipse(ctx, x, y, 35, 14, '#517d50');
    ellipse(ctx, x - 4, y - 2, 31, 11, '#a5a95c');
  }

  for (const [x, y] of [[1740, 228], [1820, 316], [1740, 410]]) {
    ctx.save();
    ctx.translate(x, y);
    fill(ctx, '#764e35', 'M-112-40L94-24L147 35L-61 19Z');
    fill(ctx, '#ac7544', 'M-112-58L94-42L147 17L-61 1Z');
    fill(ctx, '#544735', 'M-93-48L88-34L128 9L-59-6Z');
    for (let i = 0; i < 6; i++) {
      ellipse(ctx, -54 + 25 * i, -22 + i * 2, 14, 10, '#719452');
      ellipse(ctx, -56 + 25 * i, -28 + i * 2, 11, 8, i % 2 ? '#a8ad67' : '#94a84e');
    }
    ctx.restore();
  }

  fill(ctx, '#7c5430', 'M855 834L958 854L1012 930L892 912Z');
  fill(ctx, '#c9985b', 'M855 822L958 842L1012 918L892 900Z');
  for (let i = 0; i < 5; i++) line(ctx, '#966445', 4, `M${856 + i * 19} ${830 + i * 4}l49 73`);
  fill(ctx, '#c69e6b', 'M1910 988L2144 974L2230 1080L1999 1119Z');
  line(ctx, '#795735', 14, 'M1927 1038v-136M2170 1067v-144M1996 1091v-126');
  fill(ctx, '#325b4b', 'M1854 921L2071 851L2243 922L2024 1003Z');
  fill(ctx, '#6e8c62', 'M1854 910L2071 840L2197 914L1995 970Z');
  line(ctx, '#a4ad77', 6, 'M1871 906L2071 846L2193 914');

  const edgeRows = [
    [0, 174, 305, 469, 595, 741, 909, 1030, 1181, 1340, 1500, 1660, 1822, 1980, 2155, 2310, 2430],
    [0, 178, 303, 444, 619, 755, 904, 1053, 1220, 1365, 1491, 1669, 1833, 1972, 2124, 2292, 2430],
  ];
  for (const [row, columns] of edgeRows.entries()) {
    columns.forEach((x) => tree(ctx, x, (row ? 1460 : 208) + (rand() - .5) * 155, 60 + rand() * 58));
  }
  for (const [x, y] of [[12, 560], [37, 1022], [2335, 594], [2300, 905], [1170, 299], [2110, 285]]) {
    tree(ctx, x, y, 120);
  }
  return image;
}

function tree(ctx, x, y, size) {
  ellipse(ctx, x + 17, y, size, size * .36, '#2c59385f');
  line(ctx, '#614d36', size * .16, `M${x} ${y}l5 ${-size * 1.4}`);
  ellipse(ctx, x, y - size * .85, size, size * .7, '#305d44');
  ellipse(ctx, x - size * .23, y - size * 1.08, size * .76, size * .63, '#5b8650');
  ellipse(ctx, x - size * .42, y - size * 1.22, size * .53, size * .42, '#88a258');
}

export function paintProp(ctx, kind, pose) {
  switch (kind) {
    case 'shrub':
      for (const [x, y, size] of [[-25, -32, 24], [5, -52, 32], [31, -37, 23], [0, -23, 37]]) {
        ellipse(ctx, x, y, size, size * .8, '#395f40');
        ellipse(ctx, x - 4, y - 5, size * .86, size * .6, '#769950');
        if (pose === 'idle') ellipse(ctx, x + 3, y, 6, 5, '#e57973');
      }
      break;
    case 'bird':
      ellipse(ctx, -4, -26, 25, 17, '#305b58');
      ellipse(ctx, -22, -41, 17, 16, '#47756d');
      ellipse(ctx, -21, -27, 13, 14, '#d17d55');
      ellipse(ctx, -27, -45, 2.8, 2.8, '#161f19');
      fill(ctx, '#e5b76e', 'M-37-40l-9 3 10 3z');
      line(ctx, '#735d41', 2.3, 'M-12-12l-2 12m9-13L0 0');
      break;
    case 'reeds':
      line(ctx, '#4e6b35', 4, 'M0 0Q-15-45-37-66M0 0v-106M0 0q17-50 29-79M0 0q28-28 44-37');
      line(ctx, '#996140', 12, 'M-2-89v-23m30 35 6-23');
      break;
    case 'basket':
      line(ctx, '#8c6038', 8, 'M-31-29Q-32-83 0-81Q37-76 32-25');
      fill(ctx, '#99653e', 'M-44-42h88q-3 42-34 43h-20q-26-4-34-43Z');
      ellipse(ctx, 0, -43, 44, 13, '#bf9257');
      ellipse(ctx, 0, -43, 35, 9, '#644a34');
      break;
    case 'chime':
      line(ctx, '#764e34', 8, 'M0-3v-82M-32-60q31-66 63 0');
      ellipse(ctx, 0, -5, 25, 8, '#a57b4c');
      fill(ctx, '#557e50', 'M-38-77l38-31 39 31z');
      line(ctx, '#e4bc60', 8, 'M-17-70v30M0-70v40M17-70v28');
      break;
    case 'leafToken':
      fill(ctx, '#f1c04f', 'M-40-4Q-45-66 44-76Q48-11-40-4Z');
      line(ctx, '#8b5e2c', 4, 'M-43-3Q-9-30 24-55');
      break;
    case 'waveToken':
      fill(ctx, '#7ac3b0', 'M-35-9Q-55-23-45-44Q-37-57-22-54Q-13-77 0-74Q15-75 20-57Q44-62 48-40Q48-15 25-13Q8 3-3-10Q-18 4-35-9Z');
      line(ctx, '#316e69', 4, 'M-25-27q10-16 24-8t25-7');
      break;
    case 'magnifier':
      line(ctx, '#a77744', 15, 'M-28-2l26-35');
      ellipse(ctx, 14, -55, 29, 26, '#b98542');
      ellipse(ctx, 14, -55, 21, 19, '#a3dfc9');
      break;
    case 'lantern':
      fill(ctx, '#3a6250', 'M-45-4h90l-7-15H-36zM-33-65h66L9-84H-9z');
      fill(ctx, '#c49350', 'M-32-64L-37-20h74l-5-44z');
      ellipse(ctx, 0, -43, 21, 16, '#ffdc8e');
      line(ctx, '#556c52', 4, 'M-28-62l56 40M28-62l-56 40');
      break;
  }
}
