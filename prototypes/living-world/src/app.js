import './style.css';
import { loadIllustrations } from './art.js';
import { createRecorder, frog, initialState, transition, world } from './state.js';
import { projectFrame } from './presentation.js';
import { createAudio, narration, waterModelPrompt } from './narration.js';
import { icons } from './icons.js';
import { bindSceneInputs, bindTap } from './input.js';
import { prepareOffline } from './offline.js';
import { bindActivities } from './activities/panel.js';
import { rippleSource } from './activities/model.js';

const query = new URLSearchParams(location.search);
const engine = query.get('engine') === 'phaser' ? 'phaser' : 'pixi';
const benchmarking = query.get('benchmark') === '1';
const ownerReview = import.meta.env.MODE === 'owner-review';
const motionPreference = matchMedia('(prefers-reduced-motion: reduce)');
let state = initialState(motionPreference.matches);
const audio = createAudio();
const session = [...crypto.getRandomValues(new Uint8Array(12))]
  .map((byte) => byte.toString(16).padStart(2, '0')).join('');
const recorder = createRecorder(`local-${session}`);

document.querySelector('#app').innerHTML = `
  <main class="shell">
    <header class="top">
      <div class="identity">
        <span class="badge">${icons.pond}</span>
        <div><p class="project">Living World</p><h1>The Pond</h1></div>
      </div>
      <button id="caregiver-toggle" class="control caregiver-toggle" aria-expanded="false" aria-controls="caregiver">
        ${icons.caregiver}<span>Caregiver</span>
      </button>
    </header>
    <section class="play-card" aria-label="Interactive pond">
      <div id="scene" class="scene" data-engine="${engine}">
        <div id="art" aria-hidden="true"></div>
        <p id="status" role="status">Opening the pond…</p>
        <div id="targets" hidden>
          <button class="hit water-target" id="water-target" aria-label="Make a ripple in the water"></button>
          <button class="hit object-target frog-target" id="frog-target" aria-label="Tap the frog"></button>
          <button class="hit object-target leaf-target" id="leaf-target"
            aria-label="Move the golden leaf" aria-describedby="leaf-help"></button>
        </div>
      </div>
      <div class="controls">
        <div class="buttons" role="group" aria-label="Pond controls">
          <button id="light" class="control" aria-pressed="false" disabled>Night</button>
          <button id="sound" class="control" aria-pressed="false" disabled>Sound</button>
          <button id="motion" class="control" aria-pressed="false" disabled>Reduce motion</button>
          <button id="activities-toggle" class="control" aria-expanded="false" aria-controls="activities">
            ${icons.pond}<span>Pond play</span>
          </button>
        </div>
        <p class="hint">${icons.leaf}<span>Tap the frog. Drag the leaf.</span></p>
      </div>
    </section>
    <section id="activities" class="pond-activities" hidden aria-label="Pond play"></section>
    <p id="leaf-help" class="visually-hidden">Drag the leaf, or use the arrow keys while focused.</p>
    <aside id="caregiver" hidden aria-labelledby="caregiver-title">
      <h2 id="caregiver-title">Explore together</h2>
      <div class="prompts">
        <div><h3>Water model</h3><p id="water-model-prompt"></p></div>
        <div><h3>Make-believe</h3><p>${narration.story}</p></div>
      </div>
      <div id="activity-caregiver" class="prompts activity-prompts">
        <div><h3>Pond play prompt</h3><p data-prompt></p></div>
        <div><h3>Try away from the screen</h3><p data-offline></p></div>
      </div>
      ${ownerReview ? `<div class="owner-art">
        <label for="art-pack">Owner review art</label>
        <select id="art-pack" disabled>
          <option value="placeholder">Original placeholder</option>
          <option value="a">A · Illustrated encyclopedia</option>
          <option value="b">B · Expressive painted world</option>
        </select>
        <p id="art-pack-status" class="note" role="status"></p>
        <details id="underwater-art" hidden>
          <summary>Underwater illustration</summary>
          <div id="underwater-picture"></div>
        </details>
      </div>` : ''}
      <p class="note">${narration.audioNote} Export the in-memory observation fixture for adult testing.</p>
      <div class="buttons">
        <button id="listen" class="control">Read play prompt</button>
        <button id="export" class="control">Export local JSON</button>
      </div>
      <p id="speech-status" class="note" role="status"></p>
    </aside>
  </main>`;

const byId = (id) => document.getElementById(id);
const scene = byId('scene');
const light = byId('light');
const sound = byId('sound');
const motion = byId('motion');
const modelPrompt = byId('water-model-prompt');
const leafTarget = byId('leaf-target');
let renderer;
let ownerArt;
let pendingFrame;
let choseMotion = false;

function syncControls() {
  light.innerHTML = `${state.night ? icons.moon : icons.sun}<span>Night</span>`;
  sound.innerHTML = `${state.muted ? icons.silent : icons.sound}<span>Sound</span>`;
  motion.innerHTML = `${icons.motion}<span>Reduce motion</span>`;
  light.setAttribute('aria-pressed', String(state.night));
  sound.setAttribute('aria-pressed', String(!state.muted));
  motion.setAttribute('aria-pressed', String(state.reduced));
  modelPrompt.textContent = waterModelPrompt(state.reduced);
}

function positionTarget(target, point) {
  target.style.left = `${point.x / world.width * 100}%`;
  target.style.top = `${point.y / world.height * 100}%`;
}

function draw(now) {
  pendingFrame = undefined;
  const { frame, animating } = projectFrame(state, now);
  (ownerArt ?? renderer).draw(frame, state, now);
  if (animating) scheduleDraw();
}

function scheduleDraw() {
  if (renderer && pendingFrame === undefined) pendingFrame = requestAnimationFrame(draw);
}

function dispatch(action) {
  const result = transition(state, action, performance.now());
  if (result.state === state) return;
  state = result.state;
  if (result.observation) recorder.append(result.observation);
  if (result.cue) audio.play(result.cue);
  if (action.type === 'toggle-sound') audio.setEnabled(!state.muted);
  if (['toggle-light', 'toggle-sound', 'set-reduced'].includes(action.type)) syncControls();
  positionTarget(leafTarget, state.leaf);
  leafTarget.classList.toggle('dragging', Boolean(state.drag));
  scheduleDraw();
}

syncControls();
positionTarget(byId('frog-target'), frog);
positionTarget(leafTarget, state.leaf);
bindSceneInputs(scene, dispatch, () => state);
const setActivityArt = bindActivities({
  toggle: byId('activities-toggle'), root: byId('activities'), caregiver: byId('activity-caregiver'),
  playCue: (kind) => audio.play(kind),
  previewRipple: (choice) => {
    if (!state.drag) dispatch({ type: 'preview-ripple', ...rippleSource(state.leaf, world.width, choice) });
  },
});
bindTap(light, () => dispatch({ type: 'toggle-light' }));
bindTap(sound, () => dispatch({ type: 'toggle-sound' }));
bindTap(motion, () => {
  choseMotion = true;
  dispatch({ type: 'set-reduced', enabled: !state.reduced });
});
motionPreference.addEventListener('change', ({ matches }) => {
  if (!choseMotion) dispatch({ type: 'set-reduced', enabled: matches });
});
bindTap(byId('caregiver-toggle'), (event) => {
  const panel = byId('caregiver');
  panel.hidden = !panel.hidden;
  event.currentTarget.setAttribute('aria-expanded', String(!panel.hidden));
});
bindTap(byId('listen'), () => {
  byId('speech-status').textContent = audio.speak()
    ? ''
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

async function bindOwnerArt(images) {
  const select = byId('art-pack');
  const status = byId('art-pack-status');
  const underwater = byId('underwater-art');
  let active = 'placeholder';

  async function choose(id) {
    select.disabled = true;
    status.textContent = id === 'placeholder' ? '' : 'Loading art…';
    try {
      let next;
      if (id !== 'placeholder') {
        const { loadOwnerArt } = await import('./owner-art.js');
        next = await loadOwnerArt(id, images);
      }
      ownerArt?.canvas.remove();
      ownerArt = next;
      renderer.canvas.hidden = Boolean(next);
      if (next) byId('art').append(next.canvas);
      byId('underwater-picture').replaceChildren(...(next ? [next.underwater] : []));
      underwater.hidden = !next;
      setActivityArt(next?.thumbnails ?? {});
      const now = performance.now();
      (next ?? renderer).draw(projectFrame(state, now).frame, state, now);
      scene.dataset.pack = active = id;
      status.textContent = '';
    } catch (error) {
      status.textContent = 'This pack could not load. The current art is still active.';
      console.error(error);
    } finally {
      select.value = active;
      select.disabled = false;
    }
  }

  select.addEventListener('change', () => { void choose(select.value); });
  const requested = query.get('pack');
  await choose(requested === 'a' || requested === 'b' ? requested : 'placeholder');
}

async function openPond() {
  const [module, images] = await Promise.all([
    engine === 'phaser' ? import('./renderers/phaser.js') : import('./renderers/pixi.js'),
    loadIllustrations(),
  ]);
  renderer = await module.createRenderer(byId('art'), images);
  if (ownerReview) await bindOwnerArt(images);
  else renderer.draw(projectFrame(state, performance.now()).frame);
  byId('status').hidden = true;
  byId('targets').hidden = false;
  for (const control of [light, sound, motion]) control.disabled = false;
  scene.dataset.ready = 'true';
  if (benchmarking) {
    const { measureScene } = await import('./benchmark.js');
    window.pondBenchmark = () => measureScene(ownerArt ?? renderer);
  } else {
    prepareOffline().then((ready) => {
      scene.dataset.offlineReady = String(ready);
    }).catch(() => { scene.dataset.offlineReady = 'false'; });
  }
}

openPond().catch((error) => {
  console.error(error);
  byId('status').textContent = 'The pond could not open. Try a browser with WebGL enabled.';
});
