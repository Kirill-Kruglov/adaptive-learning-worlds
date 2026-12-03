import './style.css';
import { boundCamera, panCamera, screenToWorld, worldToScreen, zoomCamera } from './camera.js';
import { createArbiter } from './gestures.js';
import { bindInventoryDrag, bindReturnGesture } from './local-ui.js';
import { boundLeaf, objects, places, tokenById, tokens } from './map.js';
import { paintScene } from './scene.js';
import { freshSave, readSave, writeSave } from './save.js';
import { activityView, icon, inventoryView, labels } from './views.js';
import { changeWorld, lampLit, nestReady, tokenAvailable } from './world.js';

const app = document.querySelector('#app');
app.innerHTML = ''
  + '<header class="masthead"><div class="title-mark" aria-hidden="true">≈</div><h1>Willow Pond</h1>'
  + '<button class="settings-open" id="open-settings">' + icon('settings', '⚙') + 'Controls</button></header>'
  + '<div class="world-frame">'
  + '<div id="viewport" class="viewport" tabindex="0" aria-label="Explore Willow Pond" aria-describedby="camera-help">'
  + '<canvas id="scene" aria-hidden="true"></canvas><div id="targets"></div>'
  + '<p class="visually-hidden" id="camera-help">Drag to move the camera. Pinch to zoom. Arrow keys pan, and plus and minus change zoom. Places and camera buttons also move the view.</p></div>'
  + '<section id="activity" class="activity" hidden aria-labelledby="activity-title"><header class="activity-header">'
  + '<button id="back-world">' + icon('back', '‹') + 'Back to world</button><h2 id="activity-title"></h2></header>'
  + '<div id="activity-content"></div></section>'
  + '<footer class="dock"><div id="map-tools" class="map-tools">'
  + '<details id="places"><summary>Places</summary><div class="places-list">' + Object.entries(places).map(([id, { label }]) =>
    '<button type="button" data-jump="' + id + '">' + label + '</button>'
  ).join('') + '</div></details><div id="camera-tools" class="camera-tools" role="group" aria-label="Camera controls">'
  + '<button data-pan="left" aria-label="Pan left">←</button><button data-pan="right" aria-label="Pan right">→</button>'
  + '<button data-pan="up" aria-label="Pan up">↑</button><button data-pan="down" aria-label="Pan down">↓</button>'
  + '<button data-zoom="out" aria-label="Zoom out">−</button><button data-zoom="in" aria-label="Zoom in">+</button>'
  + '</div></div><div id="inventory" data-inventory><button id="basket" aria-controls="basket-items" aria-expanded="false">'
  + icon('basket-mark', '▤') + 'Basket <span id="basket-count"></span></button><div id="basket-items" hidden></div></div></footer></div>'
  + '<p class="status" id="status" role="status"></p><div id="drag-ghost" hidden aria-hidden="true"></div>'
  + '<dialog id="settings" aria-labelledby="settings-heading"><form method="dialog"><header><h2 id="settings-heading">Controls</h2>'
  + '<button value="close" aria-label="Close controls">✕</button></header></form>'
  + '<label><input type="checkbox" id="show-buttons"> Show camera buttons</label>'
  + '<label><input type="checkbox" id="return-gesture"> Two-finger swipe right to return</label>'
  + '<label>Motion <select id="motion"><option value="system">Follow device</option><option value="reduced">Reduced</option>'
  + '<option value="full">Animated</option></select></label>'
  + '<p class="save-note" id="save-note" aria-live="polite"></p><div class="activity-actions">'
  + '<button id="save-world">Save now</button><button id="restore-world">Restore saved</button><button id="reset-world">Reset world</button></div>'
  + '<div id="confirm-reset" hidden><p>Start again with an empty basket and a fresh world?</p>'
  + '<button id="reset-confirm">Reset local world</button><button id="reset-cancel">Keep world</button></div></dialog>';

const get = (id) => document.getElementById(id);
const viewport = get('viewport');
const stage = get('scene');
const context = stage.getContext('2d');
const activity = get('activity');
const content = get('activity-content');
const dock = get('inventory');
const media = matchMedia('(prefers-reduced-motion: reduce)');
const store = { getItem: (key) => localStorage.getItem(key), setItem: (key, value) => localStorage.setItem(key, value) };
const decoded = readSave(store);
let snapshot = decoded.save;
let preserveSave = ['version', 'invalid'].includes(decoded.status);
let saveMessage = describeSave(decoded.status);
let view = { width: 1, height: 1, resolution: 1 };
let dragLeaf;
let beforeGesture;
let active;
let entrance;
let selected;
let basketOpen = false;
let worldBasketOpen = false;
let frame;
let lastPaint = 0;

function describeSave(status) {
  return {
    empty: 'This world saves on this browser.',
    ok: 'Restored the local world.',
    version: 'This saved world uses another version. Reset to replace it.',
    invalid: 'This saved world cannot be read. Reset to replace it.',
    unavailable: 'Local storage is unavailable. This open session still works.',
  }[status];
}

function save() {
  if (!preserveSave) {
    saveMessage = writeSave(store, snapshot) ? 'Saved on this browser.' : describeSave('unavailable');
  }
  get('save-note').textContent = saveMessage;
}

function update(next) {
  if (next === snapshot.world) return false;
  snapshot = { ...snapshot, world: next };
  save();
  return true;
}

function reduced() {
  return snapshot.settings.motion === 'reduced' || (snapshot.settings.motion === 'system' && media.matches);
}

function positionTargets() {
  if (active) return;
  for (const { item, button } of targets) {
    const point = item.id === 'leaf' ? dragLeaf ?? snapshot.world.leaf : item;
    const { x, y } = worldToScreen(point, snapshot.camera, view);
    button.hidden = (tokenById.has(item.id) && !tokenAvailable(snapshot.world, item.id))
      || x < 23 || x > view.width - 23 || y < 23 || y > view.height - 23;
    button.style.left = x + 'px';
    button.style.top = y + 'px';
  }
  viewport.dataset.cameraX = snapshot.camera.x.toFixed(2);
  viewport.dataset.cameraY = snapshot.camera.y.toFixed(2);
  viewport.dataset.cameraZoom = snapshot.camera.zoom.toFixed(3);
  viewport.dataset.nestReady = String(nestReady(snapshot.world));
  viewport.dataset.lampLit = String(lampLit(snapshot.world));
}

const targets = [...tokens.map((item) => ({ ...item, kind: 'token', label: 'Collect ' + item.mark + ' paper token' })), ...objects].map((item) => {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'hotspot ' + item.kind;
  button.dataset.hit = item.id;
  button.setAttribute('aria-label', item.label);
  if (item.id === 'leaf') button.setAttribute('title', 'Drag or use arrow keys');
  if (item.activity) {
    const glyphs = { pond: '≈', bird: '◒', circuit: '✦' };
    const titles = { pond: 'Water’s edge', bird: 'Bird nest', circuit: 'Workshop' };
    button.innerHTML = icon('portal-glyph', glyphs[item.activity]) + '<span class="portal-label">' + titles[item.activity] + '</span>';
  }
  get('targets').append(button);
  return { item, button };
});

function tick(now) {
  frame = undefined;
  if (active || document.hidden || !context) return;
  // Limit scenic animation to 30 paints/s. Input and reduced-motion redraws can paint immediately.
  if (!lastPaint || now - lastPaint >= 30 || reduced()) {
    paintScene(context, snapshot.camera, view, snapshot.world, dragLeaf, reduced() ? 0 : now);
    lastPaint = now;
  }
  if (!reduced()) schedule();
}

function schedule() {
  if (frame === undefined && !active && !document.hidden) frame = requestAnimationFrame(tick);
}

function refreshMap() {
  positionTargets();
  lastPaint = 0;
  schedule();
}

function resize() {
  if (!viewport.clientHeight || !viewport.clientWidth) return;
  if (viewport.clientWidth !== view.width || viewport.clientHeight !== view.height) cancelPointer();
  view = { width: viewport.clientWidth, height: viewport.clientHeight, resolution: Math.min(1.5, devicePixelRatio || 1) };
  stage.width = Math.ceil(view.width * view.resolution);
  stage.height = Math.ceil(view.height * view.resolution);
  snapshot.camera = boundCamera(snapshot.camera, view);
  refreshMap();
}

function syncSettings() {
  const { settings } = snapshot;
  get('show-buttons').checked = settings.cameraButtons;
  get('return-gesture').checked = settings.returnGesture;
  get('motion').value = settings.motion;
  get('camera-tools').hidden = !settings.cameraButtons;
  document.documentElement.dataset.reduced = String(reduced());
  get('save-note').textContent = saveMessage;
  refreshMap();
}

function focusByKey(root, key) {
  const target = Array.from(root.querySelectorAll('[data-key]')).find((button) => button.dataset.key === key && !button.disabled);
  target?.focus({ preventScroll: true });
}

function renderInventory() {
  const key = dock.contains(document.activeElement) ? document.activeElement.dataset.key : undefined;
  get('basket-count').textContent = String(snapshot.world.inventory.length);
  get('basket').setAttribute('aria-expanded', String(basketOpen));
  get('basket-items').hidden = !basketOpen;
  get('basket-items').innerHTML = inventoryView(snapshot.world, selected);
  if (key) focusByKey(dock, key);
}

function renderActivity(focus) {
  if (!active) return;
  const key = focus ?? (activity.contains(document.activeElement) ? document.activeElement.dataset.key : undefined);
  get('activity-title').textContent = labels[active];
  content.innerHTML = activityView(active, snapshot.world, selected);
  if (key) focusByKey(activity, key);
}

function announce(message) { get('status').textContent = message; }

function enter(item) {
  entrance = item.id;
  active = item.activity;
  selected = undefined;
  viewport.hidden = true;
  activity.hidden = false;
  get('map-tools').hidden = true;
  worldBasketOpen = basketOpen;
  basketOpen ||= active === 'bird';
  announce('');
  renderActivity();
  renderInventory();
  get('back-world').focus();
}

function leave({ focus = true } = {}) {
  if (!active) return;
  inventoryDrag.clear();
  selected = undefined;
  active = undefined;
  basketOpen = worldBasketOpen;
  activity.hidden = true;
  viewport.hidden = false;
  get('map-tools').hidden = false;
  announce('');
  renderInventory();
  resize();
  if (focus) {
    const returnTarget = targets.find(({ item, button }) => item.id === entrance && !button.hidden)?.button;
    (returnTarget ?? viewport).focus({ preventScroll: true });
  }
}

function jump(to) {
  leave({ focus: false });
  get('places').open = false;
  const { x, y } = places[to];
  snapshot.camera = boundCamera({ ...snapshot.camera, x, y }, view);
  save();
  refreshMap();
  viewport.focus({ preventScroll: true });
}

function tap(id) {
  const token = tokenById.get(id);
  if (token) {
    const focused = document.activeElement?.dataset.hit === id;
    if (update(changeWorld(snapshot.world, { type: 'collect', id }))) {
      announce('Paper ' + token.mark + ' token in your basket.');
      renderInventory();
      refreshMap();
      if (focused) {
        const next = targets.find(({ button, item }) => tokenById.has(item.id) && !button.hidden);
        (next?.button ?? get('basket')).focus({ preventScroll: true });
      }
    }
    return;
  }
  const object = objects.find((item) => item.id === id);
  if (object?.activity) enter(object);
  else if (id === 'leaf') announce('Drag the leaf, or use its arrow keys.');
}

function changeCamera(change) {
  snapshot.camera = change(snapshot.camera, view);
  refreshMap();
}

function resolveGesture(result) {
  if (!result) return;
  switch (result.type) {
    case 'begin':
      beforeGesture = snapshot.camera;
      break;
    case 'pan':
      changeCamera((camera, size) => panCamera(camera, size, result.dx, result.dy));
      break;
    case 'pinch':
      changeCamera((camera, size) => zoomCamera(camera, size, result.scale, result.before, result.after));
      break;
    case 'preview-object': {
      const start = screenToWorld(result.origin, snapshot.camera, view);
      const next = screenToWorld(result.point, snapshot.camera, view);
      const leaf = snapshot.world.leaf;
      dragLeaf = boundLeaf({ x: leaf.x + next.x - start.x, y: leaf.y + next.y - start.y });
      refreshMap();
      break;
    }
    case 'rollback-object':
      dragLeaf = undefined;
      refreshMap();
      break;
    case 'commit-object':
      if (dragLeaf) update(changeWorld(snapshot.world, { type: 'move-leaf', point: dragLeaf }));
      dragLeaf = undefined;
      beforeGesture = undefined;
      refreshMap();
      break;
    case 'commit-camera':
      beforeGesture = undefined;
      save();
      break;
    case 'tap':
      beforeGesture = undefined;
      if (result.hit) tap(result.hit);
      break;
    case 'cancel':
      if (beforeGesture) snapshot.camera = beforeGesture;
      beforeGesture = undefined;
      dragLeaf = undefined;
      refreshMap();
      break;
  }
}

const pointer = createArbiter();
const pressedPointers = new Set();
const localPointer = (event) => {
  const rect = viewport.getBoundingClientRect();
  return { id: event.pointerId, x: event.clientX - rect.left, y: event.clientY - rect.top };
};
viewport.addEventListener('pointerdown', (event) => {
  if (event.button !== 0) return;
  const hit = event.target.closest('[data-hit]')?.dataset.hit;
  pressedPointers.add(event.pointerId);
  resolveGesture(pointer.start(localPointer(event), hit));
  viewport.setPointerCapture(event.pointerId);
});
viewport.addEventListener('pointermove', (event) => resolveGesture(pointer.move(localPointer(event))));
viewport.addEventListener('pointerup', (event) => {
  pressedPointers.delete(event.pointerId);
  resolveGesture(pointer.move(localPointer(event)));
  resolveGesture(pointer.end(event.pointerId));
});
function cancelPointer() {
  pressedPointers.clear();
  resolveGesture(pointer.cancel());
}
app.addEventListener('pointerdown', (event) => {
  if (pressedPointers.size && !viewport.contains(event.target)) cancelPointer();
}, { capture: true });
viewport.addEventListener('pointercancel', cancelPointer);
viewport.addEventListener('lostpointercapture', (event) => {
  if (pressedPointers.has(event.pointerId)) cancelPointer();
});
viewport.addEventListener('click', (event) => {
  const id = event.target.closest('[data-hit]')?.dataset.hit;
  if (event.detail === 0 && id) tap(id);
});

const keyMoves = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
function panDirection(dx, dy) {
  changeCamera((camera, size) => panCamera(camera, size, -dx * size.width * .35, -dy * size.height * .35));
  save();
}
function zoomDirection(scale) {
  changeCamera((camera, size) => zoomCamera(camera, size, scale, { x: size.width / 2, y: size.height / 2 }));
  save();
}

viewport.addEventListener('keydown', (event) => {
  const move = keyMoves[event.key];
  if (move) {
    event.preventDefault();
    if (event.target.dataset.hit === 'leaf') {
      const leaf = snapshot.world.leaf;
      update(changeWorld(snapshot.world, { type: 'move-leaf', point: { x: leaf.x + move[0] * 22, y: leaf.y + move[1] * 22 } }));
      refreshMap();
    } else panDirection(...move);
  } else if (['+', '=', '-'].includes(event.key)) {
    event.preventDefault();
    zoomDirection(event.key === '-' ? .8 : 1.25);
  }
});

get('map-tools').addEventListener('click', (event) => {
  const target = event.target.closest('button');
  if (!target) return;
  if (target.dataset.jump) jump(target.dataset.jump);
  const motions = { left: [-1, 0], right: [1, 0], up: [0, -1], down: [0, 1] };
  if (target.dataset.pan) panDirection(...motions[target.dataset.pan]);
  if (target.dataset.zoom) zoomDirection(target.dataset.zoom === 'in' ? 1.25 : .8);
});

function drop(id, slot) {
  if (active !== 'bird') return;
  if (!update(changeWorld(snapshot.world, { type: 'place-token', id, slot }))) return;
  selected = undefined;
  renderInventory();
  renderActivity(slot);
}
const inventoryDrag = bindInventoryDrag(dock, get('drag-ghost'), () => active === 'bird', drop);
bindReturnGesture(activity, () => snapshot.settings.returnGesture && !inventoryDrag.active(), () => leave());
get('back-world').addEventListener('click', () => leave());

dock.addEventListener('click', (event) => {
  const target = event.target.closest('button');
  if (!target || inventoryDrag.ignoreClick(event)) return;
  if (target.id === 'basket') basketOpen = !basketOpen;
  if (target.dataset.token) {
    selected = selected === target.dataset.token ? undefined : target.dataset.token;
    if (!active && selected) announce('Carrying a paper token. Find the bird nest.');
  }
  renderInventory();
  renderActivity();
});

activity.addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button || button.disabled || button.id === 'back-world') return;
  const { dataset } = button;
  if ('garden' in dataset) return jump('garden');
  if (dataset.slot && selected && !snapshot.world.bird.placements[dataset.slot]) return drop(selected, dataset.slot);
  let action;
  if (dataset.slot && snapshot.world.bird.placements[dataset.slot]) action = { type: 'take-token', slot: dataset.slot };
  if ('replay' in dataset) action = { type: 'new-nest' };
  if ('piece' in dataset) action = { type: 'circuit-piece', index: Number(dataset.piece) };
  if ('switch' in dataset) action = { type: 'circuit-switch' };
  if ('clearCircuit' in dataset) action = { type: 'circuit-clear' };
  if (dataset.pond) action = { type: 'pond', action: { type: dataset.pond, name: dataset.condition, value: dataset.value ?? null } };
  if (!action) return;
  update(changeWorld(snapshot.world, action));
  if (action.type === 'new-nest') {
    selected = undefined;
    announce('A fresh nest is ready. The placed tokens are back in the garden.');
  }
  renderInventory();
  renderActivity(dataset.pond === 'run' ? 'repeat-pond' : dataset.pond === 'repeat' ? 'run-pond' : dataset.key);
});

function loadSnapshot(next) {
  cancelPointer();
  inventoryDrag.clear();
  snapshot = next;
  leave({ focus: false });
  basketOpen = false;
  selected = undefined;
  renderInventory();
  syncSettings();
  resize();
}

get('open-settings').addEventListener('click', () => {
  get('confirm-reset').hidden = true;
  syncSettings();
  get('settings').showModal();
});
get('settings').addEventListener('change', (event) => {
  const { id, checked, value } = event.target;
  const key = { 'show-buttons': 'cameraButtons', 'return-gesture': 'returnGesture', motion: 'motion' }[id];
  if (!key) return;
  snapshot.settings = { ...snapshot.settings, [key]: id === 'motion' ? value : checked };
  syncSettings();
  save();
});
get('save-world').addEventListener('click', save);
get('restore-world').addEventListener('click', () => {
  const result = readSave(store);
  saveMessage = describeSave(result.status);
  preserveSave = ['version', 'invalid'].includes(result.status);
  if (result.status === 'ok' || result.status === 'empty') loadSnapshot(result.save);
  get('save-note').textContent = saveMessage;
});
get('reset-world').addEventListener('click', () => { get('confirm-reset').hidden = false; });
get('reset-cancel').addEventListener('click', () => { get('confirm-reset').hidden = true; });
get('reset-confirm').addEventListener('click', () => {
  loadSnapshot(freshSave());
  preserveSave = false;
  save();
  get('confirm-reset').hidden = true;
  get('save-note').textContent = 'Started a fresh local world. ' + saveMessage;
});
window.addEventListener('keydown', (event) => {
  if (event.key === 'Escape' && active && !get('settings').open) {
    event.preventDefault();
    leave();
  }
});
window.addEventListener('blur', cancelPointer);
window.addEventListener('pagehide', cancelPointer);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) cancelPointer();
  else refreshMap();
});
media.addEventListener('change', syncSettings);
new ResizeObserver(resize).observe(viewport);
syncSettings();
renderInventory();
resize();
if (!context) announce('The scene cannot draw in this browser. Places and keyboard controls remain available.');
