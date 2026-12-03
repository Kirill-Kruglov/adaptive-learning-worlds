import { map, tokens } from './map.js';
import { lampLit, nestReady, tokenAvailable } from './world.js';

function ellipse(ctx, x, y, rx, ry, fill, stroke, width = 1) {
  ctx.beginPath();
  ctx.ellipse(x, y, rx, ry, 0, 0, Math.PI * 2);
  ctx.fillStyle = fill;
  ctx.fill();
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = width;
    ctx.stroke();
  }
}

function path(ctx, points, fill, stroke, width = 1) {
  ctx.beginPath();
  for (const [method, ...args] of points) ctx[method](...args);
  if (fill) { ctx.fillStyle = fill; ctx.fill(); }
  if (stroke) { ctx.strokeStyle = stroke; ctx.lineWidth = width; ctx.stroke(); }
}

function stroke(ctx, x, y, endX, endY, color, width) {
  path(ctx, [['moveTo', x, y], ['lineTo', endX, endY]], null, color, width);
}

const accents = Array.from({ length: 420 }, (_, i) => ({
  x: (i * 137 + i % 11 * 51) % map.width,
  y: (i * 251 + i % 7 * 43) % map.height,
  size: 2 + i % 5,
}));
const trees = [
  [109, 375, 1.03], [275, 445, .84], [491, 405, .90], [631, 470, .81],
  [210, 1000, .89], [561, 1120, .55], [789, 410, .87], [944, 415, .67],
  [1435, 403, .92], [1535, 478, .76], [1692, 521, .88], [1925, 452, .95],
  [2110, 532, .9], [2202, 690, 1.12], [2090, 973, .78], [2270, 1010, .86],
  [1399, 1232, .8], [2070, 1288, 1.03], [865, 1238, .71], [303, 1268, .88],
];

function terrain(ctx) {
  const wash = ctx.createLinearGradient(0, 0, 1800, 1400);
  wash.addColorStop(0, '#e3e6b4');
  wash.addColorStop(.48, '#c6d4a3');
  wash.addColorStop(1, '#a6c396');
  ctx.fillStyle = wash;
  ctx.fillRect(0, 0, map.width, map.height);
  ellipse(ctx, 295, 300, 690, 255, '#bdce9d');
  ellipse(ctx, 1680, 245, 870, 233, '#acc291');
  ellipse(ctx, 2000, 1370, 660, 338, '#a1bd89');
  ellipse(ctx, 250, 1350, 510, 260, '#b6c896');
  ellipse(ctx, 455, 699, 318, 258, '#d8ddb0');
  ellipse(ctx, 1855, 769, 371, 290, '#c8d8a4');
  for (const { x, y, size } of accents) {
    if ((x - 1120) ** 2 / 420 ** 2 + (y - 745) ** 2 / 280 ** 2 < 1) continue;
    const pale = size % 2 ? '#dae1b5' : '#a8bd86';
    ellipse(ctx, x, y, size * 1.5, size * .6, pale);
    if (size === 5) stroke(ctx, x, y, x + 5, y - 9, '#a0b684', 1.5);
  }
  const trail = [
    ['moveTo', -70, 889], ['bezierCurveTo', 205, 865, 373, 898, 536, 890],
    ['bezierCurveTo', 770, 881, 787, 1023, 1019, 1035], ['bezierCurveTo', 1250, 1048, 1380, 997, 1490, 910],
    ['bezierCurveTo', 1640, 777, 1700, 815, 1880, 844], ['bezierCurveTo', 2080, 877, 2275, 850, 2450, 809],
  ];
  const spur = [
    ['moveTo', 1432, 951], ['bezierCurveTo', 1520, 1090, 1582, 1158, 1795, 1189], ['bezierCurveTo', 1930, 1210, 2110, 1150, 2248, 1255],
  ];
  ctx.lineCap = 'round';
  for (const points of [trail, spur]) {
    path(ctx, points, null, '#abb385', 83);
    path(ctx, points, null, '#d7b985', 69);
    path(ctx, points, null, '#e2c799', 50);
  }
}

function water(ctx, time) {
  const waterWash = ctx.createLinearGradient(930, 525, 1350, 925);
  waterWash.addColorStop(0, '#7cb6a9');
  waterWash.addColorStop(1, '#447e78');
  ellipse(ctx, 1120, 741, 405, 265, '#a4ba8b');
  ellipse(ctx, 1120, 729, 388, 252, waterWash, '#739e80', 6);
  ellipse(ctx, 1118, 674, 322, 176, '#8fc3b2');
  ellipse(ctx, 1128, 712, 314, 150, '#7eb5a7');
  ctx.save();
  ctx.beginPath();
  ctx.ellipse(1120, 729, 380, 244, 0, 0, Math.PI * 2);
  ctx.clip();
  for (let i = 0; i < 35; i++) {
    const x = 752 + (i * 79) % 714 + Math.sin(time / 780 + i) * 8;
    const y = 507 + (i * 47) % 420;
    path(ctx, [['moveTo', x, y], ['quadraticCurveTo', x + 31, y - 4, x + 66 + i % 23, y]], null,
      i % 3 ? '#9cccc0' : '#c4dac1', i % 3 ? 2 : 3);
  }
  ctx.restore();
  for (const [x, y] of [[815, 792], [888, 907], [1424, 810], [1348, 533], [1491, 718], [958, 522]]) {
    ellipse(ctx, x, y + 7, 35, 9, '#48665348');
    for (let i = -2; i <= 2; i++) {
      const sway = Math.sin(time / 720 + i) * 2;
      stroke(ctx, x + i * 5, y, x + i * 10 + sway, y - 30 - Math.abs(i) * 10, '#4f795d', 4);
      ellipse(ctx, x + i * 10 + sway, y - 29 - Math.abs(i) * 10, 4, 8, '#9a7149');
    }
  }
  for (const [x, y, radius] of [[1234, 733, 32], [975, 665, 26], [1305, 854, 34], [856, 745, 20]]) {
    ellipse(ctx, x, y + 7, radius, radius / 2.4, '#426b5b66');
    path(ctx, [['moveTo', x, y], ['lineTo', x + radius * .7, y - radius * .5],
      ['bezierCurveTo', x - radius, y - radius, x - radius * 1.6, y + radius * .4, x - 4, y + radius * .5],
      ['quadraticCurveTo', x + radius * 1.12, y + radius * .52, x + radius, y + radius * .09], ['closePath']],
    '#779b60', '#4d7558', 2);
  }
}

function tree(ctx, x, y, scale, type = 0) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  ellipse(ctx, 18, 12, 92, 26, '#52694d39');
  path(ctx, [['moveTo', -19, 5], ['quadraticCurveTo', -9, -37, -14, -91], ['lineTo', -49, -146],
    ['lineTo', -30, -151], ['lineTo', 4, -113], ['lineTo', 46, -161], ['lineTo', 58, -147],
    ['lineTo', 21, -89], ['quadraticCurveTo', 12, -43, 26, 4], ['closePath']], '#94774d', '#785e44', 4);
  stroke(ctx, 5, -82, 8, -16, '#ad8d57', 3);
  const shades = type ? ['#809c61', '#a2b776', '#bdd08b'] : ['#769260', '#8da96d', '#abc181'];
  ellipse(ctx, -22, -146, 74, 52, shades[0]);
  ellipse(ctx, 38, -156, 64, 67, shades[0]);
  ellipse(ctx, -52, -171, 61, 52, shades[1]);
  ellipse(ctx, -4, -204, 68, 59, shades[1]);
  ellipse(ctx, 43, -191, 57, 47, shades[1]);
  ellipse(ctx, -29, -216, 49, 33, shades[2]);
  for (let i = 0; i < 7; i++) ellipse(ctx, -53 + i * 13, -206 - Math.sin(i) * 15, 4, 1.8, '#d0d798');
  ctx.restore();
}

function garden(ctx) {
  for (const [x, y, width] of [[333, 673, 148], [456, 622, 138], [522, 757, 153], [418, 810, 161]]) {
    ellipse(ctx, x + 8, y + 13, width / 2, 33, '#a9ad77');
    ellipse(ctx, x, y, width / 2, 32, '#b79b6f', '#a18c63', 4);
    ellipse(ctx, x - 2, y - 3, width / 2 - 10, 23, '#997e61');
    for (let i = -2; i <= 2; i++) {
      if (i === 0) continue;
      const left = x + i * 24;
      stroke(ctx, left, y, left + 3, y - 19, '#62734e', 3);
      ellipse(ctx, left - 6, y - 13, 12, 5, '#78975f');
      ellipse(ctx, left + 8, y - 16, 13, 6, '#a4b976');
    }
  }
  for (const [x, y] of [[286, 932], [596, 884], [269, 715], [571, 645]]) {
    for (let i = 0; i < 4; i++) {
      stroke(ctx, x + i * 9, y, x + i * 10, y - 18, '#749963', 2);
      ellipse(ctx, x + i * 10, y - 21, 4.5, 4.5, i % 2 ? '#fbebb3' : '#edc484');
    }
  }
}

function token(ctx, x, y, mark, time) {
  const lift = Math.sin(time / 570 + x) * 2;
  ellipse(ctx, x, y + 16, 16, 6, '#4d5e4939');
  ellipse(ctx, x, y - lift, 19, 19, mark === 'leaf' ? '#edc76e' : '#9ec8bd', '#4e715e', 2.5);
  if (mark === 'leaf') {
    path(ctx, [['moveTo', x - 7, y + 5 - lift], ['quadraticCurveTo', x - 8, y - 8 - lift, x + 9, y - 9 - lift],
      ['quadraticCurveTo', x + 8, y + 8 - lift, x - 7, y + 5 - lift]], '#5a8059');
  } else {
    path(ctx, [['moveTo', x - 10, y - lift], ['quadraticCurveTo', x - 4, y - 7 - lift, x + 1, y - lift],
      ['quadraticCurveTo', x + 7, y + 6 - lift, x + 11, y - lift]], null, '#426a60', 3.5);
  }
}

function leaf(ctx, point, time) {
  ctx.save();
  ctx.translate(point.x, point.y + Math.sin(time / 400) * 2);
  ctx.rotate(-.23);
  ellipse(ctx, 4, 6, 35, 10, '#325d525b');
  path(ctx, [['moveTo', -35, 0], ['quadraticCurveTo', -9, -26, 37, -5], ['quadraticCurveTo', 16, 21, -35, 0]],
    '#d5b75e', '#816e43', 2.5);
  stroke(ctx, -30, 0, 29, -4, '#9c8045', 2);
  ctx.restore();
}

function bird(ctx, ready, time) {
  const x = ready ? 1900 : 1815;
  const y = (ready ? 704 : 680) - (ready ? (Math.sin(time / 420) + 1) * 4 : 0);
  ellipse(ctx, x, y + 17, 22, 5, '#4d5c4143');
  stroke(ctx, x - 5, y + 11, x - 7, y + 18, '#86614d', 3);
  stroke(ctx, x + 5, y + 10, x + 6, y + 18, '#86614d', 3);
  path(ctx, [['moveTo', x - 13, y + 2], ['lineTo', x - 33, y + 3], ['lineTo', x - 19, y - 10], ['closePath']], '#477362');
  ellipse(ctx, x - 3, y, 26, 17, '#588773', '#426b60', 2);
  ellipse(ctx, x - 6, y + 5, 16, 9, '#b8a775');
  ellipse(ctx, x + 12, y - 11, 15, 15, '#769b79', '#4d7562', 2);
  ellipse(ctx, x + 17, y - 13, 3, 3, '#344d44');
  path(ctx, [['moveTo', x + 26, y - 11], ['lineTo', x + 39, y - 8], ['lineTo', x + 26, y - 5], ['closePath']], '#d1a269');
}

function grove(ctx, world, time) {
  tree(ctx, 1850, 760, 1.58, 1);
  stroke(ctx, 1837, 708, 1931, 711, '#8f6d48', 11);
  ellipse(ctx, 1872, 719, 49, 18, '#89684c', '#705644', 3);
  ellipse(ctx, 1872, 711, 45, 12, '#bf9a65', '#8f6d48', 3);
  for (const [i, id] of Object.values(world.bird.placements).entries()) {
    const item = tokens.find((token) => token.id === id);
    ellipse(ctx, 1849 + i * 14, 708, 6, 4, item.mark === 'leaf' ? '#edc76e' : '#9ec8bd');
  }
  bird(ctx, nestReady(world), time);
}

function workshop(ctx, lit) {
  ellipse(ctx, 1737, 1147, 168, 42, '#7182624a');
  path(ctx, [['moveTo', 1610, 1029], ['lineTo', 1866, 1029], ['lineTo', 1866, 1128], ['lineTo', 1610, 1128], ['closePath']],
    '#c5a875', '#796e50', 4);
  path(ctx, [['moveTo', 1594, 1038], ['lineTo', 1694, 949], ['lineTo', 1809, 947], ['lineTo', 1885, 1040], ['closePath']],
    '#886a57', '#6f5d51', 5);
  path(ctx, [['moveTo', 1613, 1027], ['lineTo', 1698, 958], ['lineTo', 1800, 956], ['lineTo', 1865, 1029], ['closePath']], '#aa8165');
  ctx.fillStyle = '#6e8060';
  ctx.fillRect(1697, 1053, 64, 75);
  ctx.fillStyle = '#6b7561';
  ctx.fillRect(1635, 1062, 44, 34);
  ctx.fillRect(1790, 1062, 44, 34);
  if (lit) ellipse(ctx, 1813, 1079, 45, 37, '#f4d98a60');
  ctx.fillStyle = lit ? '#f7df94' : '#9ca57a';
  ctx.fillRect(1795, 1067, 34, 24);
  stroke(ctx, 1812, 1068, 1812, 1091, '#7f7455', 2);
}

function frog(ctx, time) {
  const y = 728 + Math.sin(time / 740) * 1.5;
  ellipse(ctx, 1234, y + 5, 24, 10, '#608858');
  ellipse(ctx, 1234, y - 4, 17, 12, '#a4b86f', '#537756', 2);
  for (const x of [1227, 1240]) {
    ellipse(ctx, x, y - 12, 5.5, 5.5, '#d6d79b');
    ellipse(ctx, x, y - 12, 2.5, 2.5, '#4b6b50');
  }
}

function waterEffects(ctx, time) {
  ctx.save();
  for (let i = 0; i < 3; i++) {
    const phase = (time / 2200 + i / 3) % 1;
    ctx.globalAlpha = .42 * (1 - phase);
    ellipse(ctx, 1222, 799, 6 + phase * 46, 4 + phase * 16, '#92c1ad00', '#eff3cd', 2.5);
  }
  ctx.restore();
}

const props = [
  ...trees.map(([x, y, scale], index) => ({ id: 'tree-' + index, y, draw: (ctx) => tree(ctx, x, y, scale, index % 3 === 0) })),
  { id: 'workshop.circuit', y: 1147, draw: (ctx, world) => workshop(ctx, lampLit(world)) },
  // The tree, branch, nest and bird share one ground position. Their offsets are presentation poses.
  { id: 'grove.nest', y: 760, draw: (ctx, world, time) => grove(ctx, world, time) },
  { id: 'frog', y: 733, draw: (ctx, world, time) => frog(ctx, time) },
];

export function paintScene(ctx, camera, view, world, draggedLeaf, time) {
  const resolution = view.resolution;
  ctx.setTransform(resolution * camera.zoom, 0, 0, resolution * camera.zoom,
    resolution * (view.width / 2 - camera.x * camera.zoom),
    resolution * (view.height / 2 - camera.y * camera.zoom));
  terrain(ctx);
  garden(ctx);
  water(ctx, time);
  const at = draggedLeaf ?? world.leaf;
  const visible = [
    ...props,
    { id: 'leaf', y: at.y, draw: () => leaf(ctx, at, time) },
    ...tokens.filter(({ id }) => tokenAvailable(world, id)).map((item) => ({
      id: item.id, y: item.y, draw: () => token(ctx, item.x, item.y, item.mark, time),
    })),
  ];
  visible.sort((a, b) => a.y - b.y || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  for (const { draw } of visible) draw(ctx, world, time);
  waterEffects(ctx, time);
}
