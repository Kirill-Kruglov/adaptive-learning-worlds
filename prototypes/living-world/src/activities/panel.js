import './panel.css';
import './alpha-modules.css';
import { activityArt, lifeCycleArt } from '../art.js';
import { button, image, pressed } from './controls.js';
import { changeLifeCycle, frogStages, initialLifeCycle } from './life-cycle.js';
import { lifeCycleView } from './life-cycle-view.js';
import {
  baskets, changeActivity, distances, initialActivities, objects, rowFor, rowHasRoom, sortObjects, starterUnits,
} from './model.js';
import { changeResearch, initialResearch } from './research.js';
import { researchView } from './research-view.js';
import { changeRoute, initialRoute } from './routes.js';
import { routeArrowTarget, routeView } from './route-view.js';

const kinds = { frog: 'Frog', lily_pad: 'Lily pad', stone: 'Stone' };
const modes = {
  ripple: 'Ripples', life: 'Frog life cycle', route: 'Build a route',
  extend: 'Pattern path', sort: 'Sort baskets', create: 'Make a row',
};
const comparison = { near: 'Near', far: 'Far', outside: 'Out of reach' };
const positions = { near: 55, far: 43, outside: 16 };
const beat = 470;

const guidance = {
  ripple: ['Try a near and a far ripple. What changes when a ring reaches the leaf?', 'With an adult at a shallow basin, tap the water near and farther from a wide floating lid. Watch what reaches it.'],
  research: ['Invite a point or gesture before you run a test. Repeat the setup, then change just the distance or model spread. Ask what stayed the same.', 'An adult can set a wide floating lid in a shallow tray of water on a stable surface. Make equally gentle taps at two distances, keeping the same lid and water level. Stay together and empty the tray afterward.'],
  life: ['Compare the tail and legs in two pictures. Ask what might come next. The slider skips real time, and real development varies.', 'Draw or print large life-cycle pictures and arrange them together. If you visit a pond, watch from a safe path with an adult and leave animals and eggs undisturbed.'],
  route: ['Point to the next landing. Which way will the game frog go? Try another path around the reeds.', 'Place large paper squares on a table around a drawn obstacle. Move a toy or point to a path. Keep the play on the table.'],
  extend: ['Point to the part that repeats. Try two frog sounds and a lily sound, then see if you can show the same rhythm with objects.', 'Line up large cards or cloths in two shapes. Take turns extending the row or clap a rhythm for each shape.'],
  sort: ['How did you decide what goes together? Try moving the same objects into new groups.', 'With an adult, sort large pictures of pond objects by shape, then try sorting by size.'],
  create: ['Let the child make a row or a sound sequence. Copy their idea, then let them change it.', 'Lay out large picture cards or make a sequence of claps and knee taps. Take turns choosing the next sound.'],
};

const picture = (kind) => image(activityArt[kind]);
const symbol = (name) => '<span class="activity-symbol ' + name + '" aria-hidden="true"></span>';
const modeSymbols = {
  ripple: symbol('ripple-symbol'),
  life: '<span class="pattern-symbol" aria-hidden="true">' + image(lifeCycleArt.tadpole) + picture('frog') + '</span>',
  route: '<span class="pattern-symbol" aria-hidden="true">' + picture('stone') + '→' + picture('lily_pad') + '</span>',
  extend: '<span class="pattern-symbol" aria-hidden="true">' + picture('frog') + picture('lily_pad') + '</span>',
  sort: symbol('basket-symbol'),
  create: symbol('create-symbol'),
};

function compareRipples(state) {
  const distance = state.distance;
  const relation = distance ? (distance === 'outside' ? 'miss' : 'reach') : '';
  const description = relation === 'reach' ? 'The ripple can reach the leaf.'
    : relation === 'miss' ? 'The ripple stops short of the leaf.' : 'Choose a place to start a ripple.';
  const marks = distance
    ? '<span class="comparison-source" style="--source:' + positions[distance] + '%"></span>' : '';
  return '<div class="comparison-water" data-contact="' + relation + '" role="img" aria-label="' + description + '">'
    + marks + '<span class="comparison-leaf"></span></div><div class="activity-actions" role="group" aria-label="Ripple distance">'
    + Object.keys(distances).map((key) => button('<span class="distance-symbol" style="--source:'
      + positions[key] + '%" aria-hidden="true"></span>' + comparison[key], 'distance-' + key,
      'data-distance="' + key + '" aria-pressed="' + (distance === key) + '"'
    )).join('') + '</div>';
}

function sequenceTray(state, mode) {
  const extend = mode === 'extend';
  const row = rowFor(state, mode);
  const remaining = rowHasRoom(state, mode);
  const starters = extend
    ? '<div class="activity-actions starter-options" role="group" aria-label="Choose a starter pattern">'
      + Object.entries(starterUnits).map(([key, unit]) => button(unit.map(picture).join(''), 'starter-' + key,
        'data-starter="' + key + '" aria-label="' + key.toUpperCase() + ' starter" aria-pressed="' + (state.starter === key) + '"'
      )).join('') + '</div>' : '';
  const tiles = row.map((kind, i) => '<li data-step="' + i + '" data-kind="' + kind + '">'
    + picture(kind) + '<span class="visually-hidden">' + kinds[kind] + '</span></li>').join('');
  const placeholder = remaining ? '<li class="empty-slot" aria-hidden="true">+</li>' : '';
  const choices = objects.map((kind) => button(picture(kind), 'add-' + kind,
    'data-add="' + kind + '" aria-label="Add ' + kinds[kind].toLowerCase() + '"' + (remaining ? '' : ' disabled')
  )).join('');
  const edited = (extend ? state.extension : state.creation).length > 0;
  return starters + '<ol class="sequence-row" aria-label="' + (extend ? 'Pattern row' : 'Your row') + '">'
    + tiles + placeholder + '</ol><div class="activity-actions" role="group" aria-label="Row controls">' + choices
    + button(symbol('play-symbol') + (extend ? 'Play pattern' : 'Play your row'), 'play',
      'data-play aria-pressed="false"' + (row.length ? '' : ' disabled'))
    + button('Undo', 'undo', 'data-edit="undo"' + (edited ? '' : ' disabled'))
    + button('Clear added objects', 'clear', 'data-edit="clear-row"' + (edited ? '' : ' disabled')) + '</div>';
}

const locationOf = (state, id) => state.locations[id] ?? 'tray';
const label = (key) => key[0].toUpperCase() + key.slice(1) + ' basket';

function objectButtons(state, where) {
  return sortObjects.filter(({ id }) => locationOf(state, id) === where)
    .map(({ id, kind, size }) => button(picture(kind), 'object-' + id,
      'data-object="' + id + '" data-size="' + size + '" aria-label="' + size + ' ' + kinds[kind].toLowerCase()
      + '" aria-pressed="' + (id === state.selected) + '"')).join('');
}

function sortTray(state) {
  const ready = state.selected ? '' : ' disabled';
  return '<div class="activity-actions sort-tray" role="group" aria-label="Unsorted pond objects">'
    + objectButtons(state, 'tray') + button('Back to tray', 'place-tray', 'data-basket="tray"' + ready) + '</div>'
    + '<div class="baskets">' + baskets.map((key) =>
      '<div class="basket" role="group" aria-label="' + label(key) + '">'
      + '<div class="basket-objects">' + objectButtons(state, key) + '</div>'
      + button(label(key), 'place-' + key, 'data-basket="' + key + '"' + ready) + '</div>'
    ).join('') + '</div><div class="activity-actions">'
    + button('Reset baskets', 'clear-sort', 'data-edit="clear-sort"') + '</div>';
}

export function bindActivities({ toggle, root, caregiver, playCue, previewRipple }) {
  let state = initialActivities();
  let life = initialLifeCycle();
  let route = initialRoute();
  let research = initialResearch();
  let researchOpen = false;
  let mode = 'ripple';
  let playback;
  let silence;
  const choices = Object.entries(modes).map(([id, name]) => button(modeSymbols[id] + name, 'mode-' + id,
    'data-mode="' + id + '" aria-pressed="false"')).join('');
  root.innerHTML = '<nav class="activity-actions" aria-label="Optional pond play">' + choices
    + button('Back to pond', 'close', 'data-close')
    + '</nav><div class="activity-tray"></div>';
  const tray = root.querySelector('.activity-tray');

  function renderTray() {
    if (mode === 'life') return lifeCycleView(life);
    if (mode === 'route') return routeView(route);
    if (mode === 'sort') return sortTray(state);
    if (mode === 'ripple') {
      return compareRipples(state) + '<div class="alpha-section">'
        + button('Try an experiment', 'research-toggle', 'data-research-toggle' + pressed(researchOpen))
        + (researchOpen ? researchView(research) : '') + '</div>';
    }
    return sequenceTray(state, mode);
  }

  function render(preferredFocus) {
    const focused = root.contains(document.activeElement) ? document.activeElement.dataset.key : null;
    for (const item of root.querySelectorAll('[data-mode]')) {
      item.setAttribute('aria-pressed', String(item.dataset.mode === mode));
    }
    tray.innerHTML = renderTray();
    const prompt = guidance[mode === 'ripple' && researchOpen ? 'research' : mode];
    caregiver.querySelector('[data-prompt]').textContent = prompt[0];
    caregiver.querySelector('[data-offline]').textContent = prompt[1];
    if (preferredFocus || focused) {
      const key = preferredFocus ?? focused;
      const target = Array.from(root.querySelectorAll('[data-key]')).find((item) => item.dataset.key === key && !item.disabled);
      (target ?? root.querySelector('[data-mode="' + mode + '"]')).focus({ preventScroll: !key.endsWith('-outcome') });
    }
  }

  function stop() {
    if (playback !== undefined) clearTimeout(playback);
    playback = undefined;
    silence?.();
    silence = undefined;
    tray.querySelector('[data-playing]')?.removeAttribute('data-playing');
    tray.querySelector('[data-play]')?.setAttribute('aria-pressed', 'false');
  }

  function play() {
    const row = rowFor(state, mode);
    const tiles = tray.querySelectorAll('[data-step]');
    tray.querySelector('[data-play]').setAttribute('aria-pressed', 'true');
    const step = (i) => {
      if (i === row.length) return stop();
      tiles[i - 1]?.removeAttribute('data-playing');
      tiles[i].setAttribute('data-playing', '');
      silence = playCue(row[i]);
      playback = setTimeout(() => step(i + 1), beat);
    };
    step(0);
  }

  function setOpen(open) {
    root.hidden = !open;
    toggle.setAttribute('aria-expanded', String(open));
    if (open) {
      root.querySelector('[data-mode="' + mode + '"]').focus({ preventScroll: true });
      root.scrollIntoView({ block: 'nearest' });
    } else {
      stop();
      toggle.focus({ preventScroll: true });
      toggle.scrollIntoView({ block: 'nearest' });
    }
  }

  root.addEventListener('click', (event) => {
    const target = event.target.closest('button');
    if (!target || target.disabled) return;
    const action = target.dataset;
    if ('close' in action) return setOpen(false);
    if ('play' in action) {
      if (playback === undefined) play();
      else stop();
      return;
    }
    stop();
    let focus;
    if (action.mode) mode = action.mode;
    if (action.life) {
      life = changeLifeCycle(life, { type: action.life, value: action.value });
      if (action.life === 'reveal') focus = 'life-outcome';
    }
    if (action.route && target.getAttribute('aria-disabled') !== 'true') {
      route = changeRoute(route, {
        type: action.route, value: ['place', 'reach'].includes(action.route) ? Number(action.value) : action.value,
      });
    }
    if ('researchToggle' in action) researchOpen = !researchOpen;
    if (action.research) {
      research = changeResearch(research, { type: action.research, name: action.condition, value: action.value ?? null });
      if (action.research === 'run') {
        previewRipple(research.conditions.distance, research.conditions.spread);
        focus = 'research-outcome';
      }
    }
    if (action.distance) {
      state = changeActivity(state, { type: 'ripple', distance: action.distance });
      previewRipple(action.distance);
    }
    if (action.starter) state = changeActivity(state, { type: 'starter', key: action.starter });
    if (action.add) state = changeActivity(state, { type: 'add', mode, kind: action.add });
    if (action.edit) state = changeActivity(state, { type: action.edit, mode });
    if (action.object) state = changeActivity(state, { type: 'select', id: action.object });
    if (action.basket) {
      focus = 'object-' + state.selected;
      state = changeActivity(state, { type: 'place', basket: action.basket });
    }
    render(focus);
  });
  root.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') setOpen(false);
    const cell = event.target.closest('[data-route="place"]');
    if (!cell || !['ArrowLeft', 'ArrowRight', 'ArrowUp', 'ArrowDown'].includes(event.key)) return;
    event.preventDefault();
    const next = routeArrowTarget(Number(cell.dataset.value), event.key);
    root.querySelector('[data-key="route-cell-' + next + '"]')?.focus();
  });
  root.addEventListener('change', (event) => {
    if (!event.target.hasAttribute('data-life-time')) return;
    life = changeLifeCycle(life, { type: 'stage', value: frogStages[Number(event.target.value)] });
    render('model-time');
  });
  toggle.addEventListener('click', () => setOpen(root.hidden));
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  window.addEventListener('pagehide', stop);
  render();
}
