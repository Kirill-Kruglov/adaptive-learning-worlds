import { bindSceneInputs, bindTap } from '../../../prototypes/living-world/src/input.js';
import { createAudio, narration, waterModelPrompt } from '../../../prototypes/living-world/src/narration.js';
import { createRecorder, frog, initialState, transition, world } from '../../../prototypes/living-world/src/state.js';
import { dragonfly, fish, loadFrames, loadPack, paintPond } from './scene.js';

const byId = (id) => document.getElementById(id);
const scene = byId('scene');
const ctx = scene.querySelector('canvas').getContext('2d');
const status = byId('status');
const targets = byId('targets');
const packButtons = [...document.querySelectorAll('[data-pack]')];
const leafButton = byId('leaf-target');
const dragonflyButton = byId('dragonfly-target');
const fishButton = byId('fish-target');
const surfaceButtons = [byId('frog-target'), leafButton, byId('water-target'), dragonflyButton];
const light = byId('light');
const sound = byId('sound');
const motion = byId('motion');
const dive = byId('dive');
const media = matchMedia('(prefers-reduced-motion: reduce)');
const audio = createAudio();
const recorder = createRecorder(`local-${Array.from(crypto.getRandomValues(new Uint8Array(12)),
  (byte) => byte.toString(16).padStart(2, '0')).join('')}`);
const packs = new Map();
const framesReady = loadFrames();
let state = initialState(media.matches);
let motionSelected = false;
let underwater = false;
let animalAt = -Infinity;
let selected;
let frames;
let pendingFrame;
let request = 0;

function position(button, point) {
  button.style.left = `${point.x / world.width * 100}%`;
  button.style.top = `${point.y / world.height * 100}%`;
}

function sync() {
  position(leafButton, state.leaf);
  leafButton.classList.toggle('dragging', Boolean(state.drag));
  for (const button of packButtons) {
    button.setAttribute('aria-pressed', String(button.dataset.pack === selected?.id));
  }
  for (const [button, pressed] of [[light, state.night], [dive, underwater], [motion, state.reduced], [sound, !state.muted]]) {
    button.setAttribute('aria-pressed', String(pressed));
    button.disabled = !selected || (button === light && underwater);
  }
  for (const button of surfaceButtons) button.hidden = underwater;
  fishButton.hidden = !underwater;
  targets.hidden = !selected;
  dive.textContent = underwater ? 'Back to the surface' : 'Underwater';
  byId('hint').textContent = underwater ? 'Tap the fish.' : 'Tap the frog or dragonfly. Drag the leaf.';
  byId('model-prompt').textContent = waterModelPrompt(state.reduced);
}

function draw(now) {
  pendingFrame = undefined;
  const result = paintPond(ctx, frames, selected, state, underwater, animalAt, now);
  scene.dataset.view = underwater ? 'underwater' : state.night ? 'night' : 'day';
  scene.dataset.pose = result.pose;
  if (result.animating) scheduleDraw();
}

function scheduleDraw() {
  if (selected && pendingFrame === undefined) pendingFrame = requestAnimationFrame(draw);
}

function dispatch(action) {
  const result = transition(state, action, performance.now());
  if (result.state === state) return;
  state = result.state;
  if (result.observation) recorder.append(result.observation);
  if (result.cue) audio.play(result.cue);
  if (action.type === 'toggle-sound') audio.setEnabled(!state.muted);
  sync();
  scheduleDraw();
}

async function switchPack(id) {
  const stamp = ++request;
  status.textContent = 'Opening the pond…';
  status.hidden = false;
  try {
    if (!ctx) throw new Error('Canvas 2D is unavailable.');
    if (!packs.has(id)) packs.set(id, loadPack(id));
    const [pack, metadata] = await Promise.all([packs.get(id), framesReady]);
    if (stamp !== request) return;
    selected = pack;
    frames = metadata;
    const url = new URL(location.href);
    url.searchParams.set('pack', id);
    if (url.protocol !== 'file:') history.replaceState(null, '', url);
    scheduleDraw();
    scene.dataset.pack = id;
    status.hidden = true;
    sync();
  } catch (error) {
    packs.delete(id);
    if (stamp !== request) return;
    console.error(error);
    status.textContent = 'This art pack could not open. Check the local preview files and reload.';
  }
}

position(byId('frog-target'), frog);
position(dragonflyButton, dragonfly);
position(fishButton, fish);
bindSceneInputs(scene, dispatch, () => state);
for (const button of packButtons) bindTap(button, () => switchPack(button.dataset.pack));
bindTap(light, () => dispatch({ type: 'toggle-light' }));
bindTap(sound, () => dispatch({ type: 'toggle-sound' }));
bindTap(motion, () => {
  motionSelected = true;
  dispatch({ type: 'set-reduced', enabled: !state.reduced });
});
bindTap(dive, () => {
  if (state.drag) return;
  underwater = !underwater;
  animalAt = -Infinity;
  sync();
  scheduleDraw();
});
for (const button of [dragonflyButton, fishButton]) {
  bindTap(button, () => {
    if (state.drag) return;
    animalAt = performance.now();
    scheduleDraw();
  });
}
media.addEventListener('change', ({ matches }) => {
  if (!motionSelected) dispatch({ type: 'set-reduced', enabled: matches });
});
bindTap(byId('listen'), () => {
  byId('speech-status').textContent = audio.speak() ? ''
    : state.muted ? 'Turn on sound to hear the prompt.' : 'An offline English voice is unavailable.';
});
bindTap(byId('export'), () => {
  const blob = new Blob([JSON.stringify(recorder.export(), null, 2)], { type: 'application/json' });
  const link = document.createElement('a');
  link.href = URL.createObjectURL(blob);
  link.download = 'pond-observations.json';
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
});
byId('story').textContent = narration.story;
sync();
switchPack(new URLSearchParams(location.search).get('pack') === 'b' ? 'b' : 'a');
