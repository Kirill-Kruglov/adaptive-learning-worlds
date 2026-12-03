import './panel.css';
import { activityArt } from '../art.js';
import {
  baskets, changeActivity, distances, initialActivities, objects, rowFor, rowHasRoom, sortObjects, starterUnits,
} from './model.js';

const kinds = { frog: 'Frog', lily_pad: 'Lily pad', stone: 'Stone' };
const modes = { ripple: 'Ripples', extend: 'Pattern path', sort: 'Sort baskets', create: 'Make a row' };
const comparison = { near: 'Near', far: 'Far', outside: 'Out of reach' };
const positions = { near: 55, far: 43, outside: 16 };
const beat = 470;

const guidance = {
  ripple: ['Try a near and a far ripple. What changes when a ring reaches the leaf?', 'With an adult at a shallow basin, tap the water near and farther from a wide floating lid. Watch what reaches it.'],
  extend: ['Point to the part that repeats. Try two frog sounds and a lily sound, then see if you can show the same rhythm with objects.', 'Line up large cards or cloths in two shapes. Take turns extending the row or clap a rhythm for each shape.'],
  sort: ['How did you decide what goes together? Try moving the same objects into new groups.', 'With an adult, sort large pictures of pond objects by shape, then try sorting by size.'],
  create: ['Let the child make a row or a sound sequence. Copy their idea, then let them change it.', 'Lay out large picture cards or make a sequence of claps and knee taps. Take turns choosing the next sound.'],
};

const picture = (kind) => '<img data-art-kind="' + kind + '" src="' + activityArt[kind] + '" alt="" draggable="false">';
const symbol = (name) => '<span class="activity-symbol ' + name + '" aria-hidden="true"></span>';
const modeSymbols = {
  ripple: symbol('ripple-symbol'),
  extend: '<span class="pattern-symbol" aria-hidden="true">' + picture('frog') + picture('lily_pad') + '</span>',
  sort: symbol('basket-symbol'),
  create: symbol('create-symbol'),
};
const button = (label, key, attributes = '') =>
  '<button type="button" class="control" data-key="' + key + '" ' + attributes + '>' + label + '</button>';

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

function renderTray(state, mode) {
  if (mode === 'ripple') return compareRipples(state);
  if (mode === 'sort') return sortTray(state);
  return sequenceTray(state, mode);
}

export function bindActivities({ toggle, root, caregiver, playCue, previewRipple }) {
  let state = initialActivities();
  let mode = 'ripple';
  let playback;
  let silence;
  const choices = Object.entries(modes).map(([id, name]) => button(modeSymbols[id] + name, 'mode-' + id,
    'data-mode="' + id + '" aria-pressed="false"')).join('');
  root.innerHTML = '<nav class="activity-actions" aria-label="Optional pond play">' + choices
    + button('Back to pond', 'close', 'data-close')
    + '</nav><div class="activity-tray"></div>';
  const tray = root.querySelector('.activity-tray');
  let art = {};

  function applyArt() {
    for (const image of root.querySelectorAll('img[data-art-kind]')) {
      const kind = image.dataset.artKind;
      image.setAttribute('src', art[kind] ?? activityArt[kind]);
    }
    if (art.leaf) root.style.setProperty('--owner-leaf', 'url("' + art.leaf + '")');
    else root.style.removeProperty('--owner-leaf');
  }

  function render(preferredFocus) {
    const focused = root.contains(document.activeElement) ? document.activeElement.dataset.key : null;
    for (const item of root.querySelectorAll('[data-mode]')) {
      item.setAttribute('aria-pressed', String(item.dataset.mode === mode));
    }
    tray.innerHTML = renderTray(state, mode);
    applyArt();
    caregiver.querySelector('[data-prompt]').textContent = guidance[mode][0];
    caregiver.querySelector('[data-offline]').textContent = guidance[mode][1];
    if (preferredFocus || focused) {
      const key = preferredFocus ?? focused;
      const target = Array.from(root.querySelectorAll('button')).find((item) => item.dataset.key === key && !item.disabled);
      (target ?? root.querySelector('[data-mode="' + mode + '"]')).focus({ preventScroll: true });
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
  });
  toggle.addEventListener('click', () => setOpen(root.hidden));
  document.addEventListener('visibilitychange', () => { if (document.hidden) stop(); });
  window.addEventListener('pagehide', stop);
  render();
  return (pictures) => {
    art = pictures;
    applyArt();
  };
}
