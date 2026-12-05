import { illustrations } from '../art.js';
import { icons } from './icons.js';
import { distances } from './water/activities/model.js';
import { canSetCondition } from './water/activities/research.js';
import { projectRipple, rippleSpreads } from './water/ripples.js';
import { lampIsLit } from './workshop.js';

const button = (attribute, value, label, art = '') =>
  `<button type="button" ${attribute}="${value}">${art}${label}</button>`;

export function createActivities(dialog, callbacks) {
  dialog.innerHTML = `
    <header class="activity-header" id="activity-grab">
      <div><span class="activity-kicker" id="activity-location"></span><h2 id="activity-title"></h2></div>
      <button type="button" id="activity-back">${icons.close} Back to map</button>
    </header>
    <section id="pond-activity" class="activity-body" hidden>
      <div class="experiment-pond">
        <svg viewBox="0 0 420 205" aria-hidden="true">
          <defs><linearGradient id="experiment-water" x2="1" y2="1"><stop stop-color="#174c4a"/><stop offset="1" stop-color="#2a8e80"/></linearGradient></defs>
          <rect width="420" height="205" fill="url(#experiment-water)"/>
          <path d="M24 35q38-7 75 0m210 4q29-4 64 1M51 167q30-6 63 0m166 7q30-8 76-3M7 69h17m37 1h30m275 77h37" fill="none" stroke="#abddac" stroke-opacity=".44" stroke-width="2" stroke-linecap="round"/>
          <path d="M75 180q17-22 38-15l-19 9 24 1a25 11-8 1 1-43 5zM314 54q21-9 40-3l-17 5 18 3a23 10-5 1 1-41-5z" fill="#7b9a59"/>
          <ellipse id="ripple-envelope" cy="105" rx="60" ry="27" fill="none" stroke="#e9f2bd" stroke-width="1.5" stroke-dasharray="5 5"/>
          <ellipse id="ripple-ring" cy="105" rx="60" ry="27" fill="none" stroke="#e6ffdb" stroke-width="2.3"/>
          <circle id="ripple-source" cy="105" r="6" fill="#fff4c7" stroke="#245958" stroke-width="2"/>
          <ellipse id="ripple-contact" cx="270" cy="103" rx="30" ry="15" fill="none" stroke="#fff6ad" stroke-width="2.7" opacity="0"/>
          <image id="research-leaf" x="245" y="83" width="50" height="44" preserveAspectRatio="none"/>
        </svg>
      </div>
      <p class="activity-intro">Will the ripple reach the floating leaf? This is a simplified model of water.</p>
      <div class="experiment-options">
        <fieldset><legend>Distance</legend>
          ${button('data-distance', 'near', 'Near')}${button('data-distance', 'far', 'Far')}${button('data-distance', 'outside', 'Further')}
        </fieldset>
        <fieldset><legend>Ripple size</legend>
          ${button('data-spread', 'short', 'Small')}${button('data-spread', 'wide', 'Wide')}
        </fieldset>
        <fieldset><legend>Predict (optional)</legend>
          ${button('data-predict', 'reach', 'Touches', icons.leaf)}${button('data-predict', 'miss', 'Falls short', icons.water)}
        </fieldset>
      </div>
      <div class="activity-actions">
        ${button('data-research', 'run', 'Make a ripple', icons.water)}
        ${button('data-research', 'repeat', 'Try again', icons.replay)}
        ${button('data-research', 'clear', 'Reset trials')}
      </div>
      <div id="trial-note" class="trial-note" aria-live="polite"></div>
      <ol id="trial-list" aria-label="Recent trials"></ol>
    </section>
    <section id="workshop-activity" class="activity-body" hidden>
      <p class="activity-intro">Join the two paths and close the switch to light the pretend lantern.</p>
      <div id="circuit-board" class="circuit-board">
        <svg viewBox="0 0 420 180" aria-hidden="true">
          <path class="board-wire" d="M359 113v31H61v-9M83 100h41m51 0h42m50 0h38m35 0h19"/>
          <path class="board-wire bridge-first" d="M124 100h51"/><path class="board-wire bridge-second" d="M217 100h50"/>
          <path class="board-wire switch-path" d="M305 100h35"/><path class="board-wire switch-open" d="M305 100l30-18"/>
          <path d="M39 90h44v45H39z" fill="#628e80" stroke="#e1ca93" stroke-width="2"/>
          <path d="m62 97-10 16h9l-3 14 14-19h-10z" fill="#f2da82"/>
          <g class="board-lamp"><circle cx="359" cy="89" r="32"/><path d="M347 96q-15-16 0-29 12-10 25 0 13 13 0 28l-4 5v8h-18v-8zM352 115h14"/></g>
          <g fill="#ffe2a2"><circle cx="124" cy="100" r="4"/><circle cx="175" cy="100" r="4"/><circle cx="217" cy="100" r="4"/><circle cx="267" cy="100" r="4"/><circle cx="305" cy="100" r="4"/><circle cx="340" cy="100" r="4"/></g>
        </svg>
      </div>
      <div class="activity-actions">
        ${button('data-part', 'first', 'First bridge')}
        ${button('data-part', 'second', 'Second bridge')}
        ${button('data-part', 'switch', 'Switch')}
        ${button('data-part', 'reset', 'Reset', icons.replay)}
      </div>
      <p id="lamp-status" aria-live="polite"></p>
    </section>`;
  const pond = dialog.querySelector('#pond-activity');
  const workshop = dialog.querySelector('#workshop-activity');
  const returnButton = dialog.querySelector('#activity-back');
  const leaf = dialog.querySelector('#research-leaf');
  const envelope = dialog.querySelector('#ripple-envelope');
  const ring = dialog.querySelector('#ripple-ring');
  const source = dialog.querySelector('#ripple-source');
  const contact = dialog.querySelector('#ripple-contact');
  const board = dialog.querySelector('#circuit-board');
  const fallbackLeaf = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(illustrations.leaf)}`;
  const leafX = 270;
  let active;
  let research;
  let runAt;
  let reduced = false;
  let swipe;

  returnButton.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => {
    active = null;
    callbacks.leave();
  });
  const header = dialog.querySelector('#activity-grab');
  header.addEventListener('pointerdown', (event) => {
    if (event.pointerType !== 'touch' || event.target.closest('button')) return;
    swipe = { id: event.pointerId, x: event.clientX, y: event.clientY };
    header.setPointerCapture(event.pointerId);
  });
  header.addEventListener('pointerup', (event) => {
    if (swipe?.id === event.pointerId && event.clientY - swipe.y > 60 && Math.abs(event.clientX - swipe.x) < 55) dialog.close();
    swipe = null;
  });
  header.addEventListener('pointercancel', () => { swipe = null; });
  dialog.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button || button.getAttribute('aria-disabled') === 'true') return;
    const { distance, spread, predict, research: action, part } = button.dataset;
    if (distance || spread) callbacks.research({ type: 'condition', name: distance ? 'distance' : 'spread', value: distance ?? spread });
    if (predict) callbacks.research({ type: 'predict', value: research.prediction === predict ? null : predict });
    if (action) {
      if (action === 'run') runAt = performance.now();
      callbacks.research({ type: action });
    }
    if (part) callbacks.circuit(part);
  });

  function drawResearch(now) {
    if (active !== 'pond.research') return;
    const { distance, spread } = research.conditions;
    const x = leafX - distances[distance];
    for (const element of [source, envelope, ring]) element.setAttribute('cx', x);
    const scale = rippleSpreads[spread];
    envelope.setAttribute('rx', 60 * scale);
    envelope.setAttribute('ry', 27 * scale);
    const age = now - (runAt ?? -10_000);
    const ripple = projectRipple({ at: 0, x, y: 105, target: { x: leafX, y: 105 }, spread }, age, reduced);
    const revealed = research.showing;
    const complete = reduced || age > 1000;
    const touching = revealed && (ripple.touching || complete && research.trials.at(-1)?.outcome === 'reach');
    ring.setAttribute('opacity', revealed && ripple.visible ? Math.max(.25, ripple.alpha) : 0);
    ring.setAttribute('rx', 60 * Math.max(.35, ripple.scale));
    ring.setAttribute('ry', 27 * Math.max(.35, ripple.scale));
    envelope.setAttribute('opacity', revealed && complete ? '.88' : '0');
    contact.setAttribute('opacity', touching ? '.94' : '0');
    leaf.setAttribute('y', 83 - (revealed ? ripple.lift : 0));
  }

  function reflectResearch() {
    for (const name of ['distance', 'spread']) {
      pond.querySelectorAll(`[data-${name}]`).forEach((option) => {
        const value = option.dataset[name];
        option.setAttribute('aria-pressed', String(research.conditions[name] === value));
        option.setAttribute('aria-disabled', String(!canSetCondition(research, name, value)));
      });
    }
    pond.querySelectorAll('[data-predict]').forEach((option) => {
      option.setAttribute('aria-pressed', String(research.prediction === option.dataset.predict));
    });
    pond.querySelector('[data-research="run"]').setAttribute('aria-disabled', String(research.showing));
    const trial = research.trials.at(-1);
    dialog.querySelector('#trial-note').textContent = research.showing
      ? (trial.outcome === 'reach' ? 'The ripple touched the leaf.' : 'The ripple stopped short of the leaf.')
      : trial ? 'Try again or change one condition to compare.' : 'Choose where the ripple starts.';
    const list = dialog.querySelector('#trial-list');
    list.replaceChildren(...research.trials.map(({ conditions, prediction, outcome }) => {
      const item = document.createElement('li');
      const distanceLabel = conditions.distance === 'outside' ? 'Further' : conditions.distance === 'far' ? 'Far' : 'Near';
      item.textContent = `${distanceLabel}, ${conditions.spread === 'wide' ? 'wide' : 'small'} ripple · ${outcome === 'reach' ? 'touched' : 'stopped short'}${prediction ? ` · you predicted ${prediction === 'reach' ? 'touch' : 'short'}` : ''}`;
      return item;
    }));
  }

  function reflectCircuit(circuit) {
    for (const [part, state] of Object.entries(circuit)) {
      workshop.querySelector(`[data-part="${part}"]`).setAttribute('aria-pressed', String(state));
      board.classList.toggle(`has-${part}`, state);
    }
    const lit = lampIsLit(circuit);
    board.classList.toggle('is-lit', lit);
    dialog.querySelector('#lamp-status').textContent = lit ? 'The lantern is lit.' : 'The lantern is dark.';
  }

  return {
    open(id, state, motionReduced, pack) {
      active = id;
      runAt = undefined;
      const isPond = id === 'pond.research';
      dialog.querySelector('#activity-location').textContent = isPond ? 'Pond dock' : 'Workshop';
      dialog.querySelector('#activity-title').textContent = isPond ? 'Ripple investigation' : 'Lantern bench';
      pond.hidden = !isPond;
      workshop.hidden = isPond;
      const frame = pack?.sprite('researchLeaf', 'idle');
      leaf.setAttribute('href', frame?.image.src ?? fallbackLeaf);
      this.update(state, motionReduced);
      dialog.showModal();
      returnButton.focus();
    },
    update(state, motionReduced) {
      research = state.research;
      reduced = motionReduced;
      if (active === 'pond.research') {
        reflectResearch();
        drawResearch(performance.now());
      }
      if (active === 'workshop.circuit') reflectCircuit(state.circuit);
    },
    draw: drawResearch,
  };
}
