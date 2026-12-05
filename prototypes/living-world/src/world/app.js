import './world.css';
import { createAudio } from '../narration.js';
import { createActivities } from './activity-views.js';
import { constrain, overview, positionGesture, toScreen, toWorld } from './camera.js';
import { installGestures, installTouchButtons } from './gestures.js';
import { icons } from './icons.js';
import { initialTrail, items, trailAction } from './inventory.js';
import { loadPack } from './pack.js';
import { objects, pick, places } from './places.js';
import { createRenderer } from './render.js';
import { restore, writeSave } from './save.js';
import { changeResearch } from './water/activities/research.js';
import { changeCircuit, initialCircuit } from './workshop.js';

const byId = (id) => document.getElementById(id);
const button = (icon, label, attrs = '') => `<button type="button" ${attrs}>${icons[icon]}<span>${label}</span></button>`;
const app = byId('world-app');
app.innerHTML = `
  <header class="site-header">
    <div class="brand"><span class="brand-sign">${icons.pond}</span><h1>Living Pond</h1></div>
    <details class="settings">
      <summary>${icons.gear}<span>Settings</span></summary>
      <div class="settings-panel">
        <label><input type="checkbox" id="motion"> Reduce motion</label>
        <label><input type="checkbox" id="sound"> Toy chime sounds</label>
        <label><input type="checkbox" id="control-labels"> Label map controls</label>
        <p id="storage-note" hidden></p>
        <p id="pack-note" hidden></p>
      </div>
    </details>
  </header>
  <section class="world-shell" aria-label="Living Pond world">
    <div class="stage" id="stage">
      <canvas id="map" aria-label="Explore the map. Arrow keys move. Plus or minus zooms. Home shows the whole map." tabindex="0"></canvas>
      <div id="map-pins">${objects.map(({ id, icon, label, place }) =>
        button(icon, label, `class="map-pin pin-${place}" data-object="${id}" aria-label="${label}" hidden`)).join('')}</div>
      <div class="map-tools" aria-label="Map controls">
        ${button('plus', 'Zoom in', 'data-camera="in" aria-label="Zoom in"')}
        ${button('minus', 'Zoom out', 'data-camera="out" aria-label="Zoom out"')}
        ${button('overview', 'Whole map', 'data-camera="overview" aria-label="Whole map"')}
      </div>
      <details class="accessible-map" id="explore">
        <summary>${icons.map}<span>Explore</span></summary>
        <section class="explore-panel" aria-label="Map objects and pan controls">
          <div class="map-pan" aria-label="Pan map">
            ${button('left', 'Pan left', 'data-camera="left" aria-label="Pan left"')}
            ${button('up', 'Pan up', 'data-camera="up" aria-label="Pan up"')}
            ${button('down', 'Pan down', 'data-camera="down" aria-label="Pan down"')}
            ${button('right', 'Pan right', 'data-camera="right" aria-label="Pan right"')}
          </div>
          ${places.map(({ id, label }) => `<div class="explore-group"><h3>${label}</h3>${objects.filter((item) => item.place === id)
            .map((item) => button(item.icon, item.label, `data-object="${item.id}" data-find`)).join('')}</div>`).join('')}
          ${button('replay', 'Replay the trail', 'id="replay"')}
        </section>
      </details>
    </div>
    <nav class="place-nav" aria-label="Places">
      ${places.map(({ id, label, icon }) => button(icon, label, `data-place="${id}"`)).join('')}
    </nav>
  </section>
  <footer class="satchel">
    <div class="satchel-items" aria-label="Satchel">
      <span class="satchel-title">${icons.bag}<strong>Satchel</strong></span>
      ${items.map(({ id, icon, label }) => button(icon, label, `class="item item-${id}" data-item="${id}"`)).join('')}
    </div>
    <p id="world-status" role="status" aria-live="polite">Drag the map or choose a place.</p>
  </footer>
  <dialog id="world-activity" aria-labelledby="activity-title"></dialog>
`;

const canvas = byId('map');
const stage = byId('stage');
const dialog = byId('world-activity');
const query = window.matchMedia('(prefers-reduced-motion: reduce)');
const audio = createAudio();
const restored = restore();
const state = restored.state;
const pins = [...app.querySelectorAll('.map-pin')];
const resolution = () => ({ width: stage.clientWidth, height: stage.clientHeight });
const reduced = () => state.settings.motion ?? query.matches;
let viewport = resolution();
let camera = initialCamera();
let pack;
let storageWritable = restored.writable;
let cameraLocation;
let activeTrigger;
let selected;
let sceneEffect;
let ringAnimations = [];
let chimeTimer;

function initialCamera() {
  if (state.camera) return constrain(state.camera, viewport);
  if (viewport.width < 580) return placeCamera(places[0]);
  return overview(viewport);
}

function placeCamera(place) {
  return constrain({ x: place.x, y: place.y, zoom: Math.max(.63, overview(viewport).zoom * 1.58) }, viewport);
}

function setNotice(id, message) {
  const element = byId(id);
  element.textContent = message;
  element.hidden = !message;
}

setNotice('storage-note', restored.notice ?? '');
const announce = (text) => { if (text) byId('world-status').textContent = text; };

function save() {
  if (!storageWritable) return;
  state.camera = camera;
  try {
    writeSave(state);
  } catch {
    storageWritable = false;
    setNotice('storage-note', 'Local storage is unavailable. This play session stays temporary.');
    announce('Local saving is unavailable. You can keep playing.');
  }
}

const activities = createActivities(dialog, {
  research(action) {
    state.research = changeResearch(state.research, action);
    activities.update(state, reduced());
    save();
  },
  circuit(part) {
    state.circuit = part === 'reset' ? initialCircuit() : changeCircuit(state.circuit, part);
    activities.update(state, reduced());
    save();
  },
  leave() {
    if (activeTrigger?.isConnected && !activeTrigger.hidden && !activeTrigger.closest('details:not([open])')) {
      activeTrigger.focus({ preventScroll: true });
    } else {
      canvas.focus({ preventScroll: true });
    }
    activeTrigger = null;
  },
});

function inventory() {
  for (const button of app.querySelectorAll('[data-item]')) {
    const { item } = button.dataset;
    const label = items.find(({ id }) => id === item).label;
    const condition = state.trail[item];
    button.setAttribute('aria-label', `${label}, ${condition === 'carried' ? 'in satchel' : condition === 'placed' ? 'used' : 'slot empty'}`);
    button.setAttribute('aria-disabled', String(condition !== 'carried'));
    button.setAttribute('aria-pressed', String(selected === item && condition === 'carried'));
  }
}

function updateNav() {
  for (const button of app.querySelectorAll('[data-place]')) {
    button.setAttribute('aria-pressed', String(cameraLocation === button.dataset.place));
  }
}

function updatePins() {
  const fitted = camera.zoom <= overview(viewport).zoom * 1.05;
  stage.classList.toggle('map-overview', fitted);
  stage.classList.toggle('map-far', fitted && viewport.width < 880);
  for (const [i, pin] of pins.entries()) {
    const entry = objects[i];
    const point = toScreen(camera, viewport, { x: entry.x, y: entry.y + entry.pinY });
    const onMap = point.x >= 30 && point.y >= 29 && point.x <= viewport.width - 55 && point.y <= viewport.height - 29;
    const used = (entry.kind === 'leafToken' && state.trail.leaf !== 'source') ||
      (entry.kind === 'waveToken' && state.trail.wave !== 'source');
    // Keep a focused pin until blur when its object is picked up.
    pin.hidden = !onMap || (used && document.activeElement !== pin);
    pin.style.left = `${point.x}px`;
    pin.style.top = `${point.y}px`;
  }
}

function update() {
  updatePins();
  updateNav();
  inventory();
}

function playChime(type) {
  clearTimeout(chimeTimer);
  if (type === 'look') return;
  if (state.settings.sound) void audio.setEnabled(true);
  audio.play('chime');
  if (type === 'wave') chimeTimer = setTimeout(() => audio.play('chime'), 190);
}

function interact(entry, trigger) {
  if (['pond.research', 'workshop.circuit'].includes(entry.id)) {
    activeTrigger = trigger;
    activities.open(entry.id, state, reduced(), pack);
    return;
  }
  const result = trailAction(state.trail, entry.id, selected);
  state.trail = result.trail;
  if (Object.hasOwn(result, 'selected')) selected = result.selected;
  if (result.effect) {
    sceneEffect = { type: result.effect, at: performance.now() };
    playChime(result.effect);
  }
  announce(result.message);
  update();
  save();
}

function aim(place, anchor = place) {
  camera = placeCamera(anchor);
  cameraLocation = place.id;
  update();
  save();
}

const pans = { left: [-105, 0], right: [105, 0], up: [0, -105], down: [0, 105] };
function cameraCommand(command) {
  if (command === 'overview') {
    camera = overview(viewport);
    cameraLocation = undefined;
  } else if (Object.hasOwn(pans, command)) {
    const [x, y] = pans[command];
    // An overview fits both axes and cannot pan. Zoom in at the center first.
    if (camera.zoom <= overview(viewport).zoom * 1.05) camera = constrain({ ...camera, zoom: camera.zoom * 1.7 }, viewport);
    camera = constrain({ ...camera, x: camera.x + x / camera.zoom, y: camera.y + y / camera.zoom }, viewport);
    cameraLocation = undefined;
  } else {
    const center = { x: viewport.width / 2, y: viewport.height / 2 };
    camera = positionGesture(camera, viewport, center, center, command === 'in' ? 1.28 : 1 / 1.28);
  }
  update();
  save();
}

app.addEventListener('click', (event) => {
  const trigger = event.target.closest('button');
  if (!trigger || trigger.getAttribute('aria-disabled') === 'true') return;
  const { place, object, camera: command, item } = trigger.dataset;
  if (place) {
    const destination = places.find(({ id }) => id === place);
    aim(destination);
    announce(destination.label);
  }
  if (command) cameraCommand(command);
  if (object) {
    const entry = objects.find(({ id }) => id === object);
    if (Object.hasOwn(trigger.dataset, 'find')) {
      aim(places.find(({ id }) => id === entry.place), entry);
      byId('explore').open = false;
      const pin = pins[objects.indexOf(entry)];
      (pin.hidden ? canvas : pin).focus({ preventScroll: true });
      interact(entry, pin);
    } else interact(entry, trigger);
  }
  if (item) {
    selected = selected === item ? null : item;
    inventory();
    announce(selected ? `${items.find(({ id }) => id === item).label} selected.` : 'Satchel item put away.');
  }
  if (trigger.id === 'replay') {
    state.trail = initialTrail();
    state.trailRun = Math.min(state.trailRun + 1, Number.MAX_SAFE_INTEGER);
    selected = null;
    sceneEffect = undefined;
    clearTimeout(chimeTimer);
    byId('explore').open = false;
    byId('explore').querySelector('summary').focus();
    announce('The berries and paper shapes are ready to collect again.');
    update();
    save();
  }
});

canvas.addEventListener('keydown', (event) => {
  const commands = { ArrowLeft: 'left', ArrowRight: 'right', ArrowUp: 'up', ArrowDown: 'down',
    '+': 'in', '=': 'in', '-': 'out', Home: 'overview' };
  const command = commands[event.key];
  if (!command || event.ctrlKey || event.metaKey || event.altKey) return;
  event.preventDefault();
  cameraCommand(command);
});
byId('map-pins').addEventListener('focusout', () => queueMicrotask(updatePins));

byId('motion').checked = reduced();
byId('sound').checked = state.settings.sound;
byId('control-labels').checked = state.settings.labelControls;
stage.classList.toggle('labeled-controls', state.settings.labelControls);
byId('motion').addEventListener('change', ({ target }) => {
  state.settings.motion = target.checked;
  save();
});
byId('sound').addEventListener('change', ({ target }) => {
  state.settings.sound = target.checked;
  void audio.setEnabled(target.checked);
  save();
});
byId('control-labels').addEventListener('change', ({ target }) => {
  state.settings.labelControls = target.checked;
  stage.classList.toggle('labeled-controls', target.checked);
  save();
});
query.addEventListener('change', () => { byId('motion').checked = reduced(); });

installGestures(canvas, {
  transform(from, to, factor) {
    camera = positionGesture(camera, viewport, from, to, factor);
    cameraLocation = undefined;
    updatePins();
    updateNav();
  },
  select(position) {
    const world = toWorld(camera, viewport, position);
    const entry = pick(world);
    if (entry) interact(entry, canvas);
    else if (((world.x - 560) / 375) ** 2 + ((world.y - 746) / 293) ** 2 < 1) {
      ringAnimations = [...ringAnimations.slice(-5), { ...world, at: performance.now() }];
    }
  },
  settle: save,
});
for (const controls of app.querySelectorAll('.map-tools, .place-nav, #map-pins')) installTouchButtons(controls);

async function start() {
  const renderer = createRenderer(canvas);
  try {
    pack = await loadPack();
  } catch (error) {
    setNotice('pack-note', `${error.message} The placeholder map is available.`);
  }
  function resize() {
    viewport = resolution();
    if (!viewport.width || !viewport.height) return;
    camera = constrain(camera, viewport);
    renderer.resize(viewport);
    update();
  }
  new ResizeObserver(resize).observe(stage);
  resize();

  function animate(now) {
    const motionReduced = reduced();
    ringAnimations = ringAnimations.filter(({ at }) => now - at < 1000);
    if (!dialog.open) {
      renderer.draw({ viewport, camera, pack, trail: state.trail, circuit: state.circuit,
        reduced: motionReduced, effect: sceneEffect, ripples: ringAnimations }, now);
    } else activities.draw(now);
    requestAnimationFrame(animate);
  }
  animate(performance.now());
  app.dataset.ready = 'true';
  app.dataset.presentation = pack?.id ?? 'placeholder';
  if (import.meta.env.PROD && window.isSecureContext && 'serviceWorker' in navigator) {
    navigator.serviceWorker.register(new URL('world-worker.js', document.baseURI)).catch(() => {
      setNotice('pack-note', 'Offline reload is unavailable on this origin.');
    });
  }
}
start().catch(() => announce('The map could not start. Try reopening the local preview in a browser with Canvas 2D.'));
