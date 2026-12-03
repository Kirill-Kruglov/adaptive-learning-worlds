import { lifeCycleArt } from '../art.js';
import { button, disabled, image, pressed } from './controls.js';
import { buildChoices, followingStage, frogStages } from './life-cycle.js';

const names = { frog_eggs: 'Eggs', tadpole: 'Tadpole', froglet: 'Froglet', adult_frog: 'Adult frog' };
const features = {
  frog_eggs: 'Dark embryos inside jelly',
  tadpole: 'Long tail for swimming',
  froglet: 'Four legs and a short tail remnant in this picture',
  adult_frog: 'Grown frog with no larval tail',
};

const picture = (stage) => image(lifeCycleArt[stage]);
const display = (stage, label = names[stage], outcome = false) => '<figure class="life-figure" data-stage="' + stage + '"'
  + (outcome ? ' tabindex="-1" data-key="life-outcome"' : '') + '>'
  + picture(stage) + '<figcaption>' + label + '<br><small>' + features[stage] + '</small></figcaption></figure>';

function choices(action, value, list = buildChoices, locked = false) {
  return list.map((stage) => button(picture(stage), action + '-' + stage,
    'data-life="' + action + '" data-value="' + stage + '" aria-label="' + names[stage] + '"'
    + (value === undefined ? '' : pressed(value === stage)) + disabled(locked)
  )).join('');
}

function timeView(state) {
  const index = frogStages.indexOf(state.stage);
  const next = followingStage(state.stage);
  const preview = next
    ? '<section class="alpha-section" aria-label="Predict the next stage">'
      + '<p class="activity-note">What might come next?</p>'
      + '<div class="activity-actions" role="group" aria-label="Next-stage picture choices">'
      + choices('predict', state.prediction ?? '', buildChoices, state.revealed)
      + button('Show next stage', 'reveal', 'data-life="reveal"' + disabled(state.revealed)) + '</div>'
      + (state.revealed
        ? '<div class="life-compare" aria-label="Prediction and model">'
          + (state.prediction ? display(state.prediction, 'Chosen picture · ' + names[state.prediction]) : '')
          + display(next, 'Next in the model · ' + names[next], true) + '</div>' : '')
      + '</section>' : '';
  return display(state.stage) + '<label class="model-time">Model time'
    + '<input type="range" min="0" max="3" step="1" value="' + index + '" data-life-time data-key="model-time" aria-valuetext="'
    + names[state.stage] + '"></label>'
    + '<p class="activity-note">Model steps skip real time. Real frogs grow at different speeds.</p>'
    + '<div class="activity-actions" role="group" aria-label="Jump to a stage">'
    + choices('stage', state.stage, frogStages) + '</div>' + preview;
}

function compareView(state) {
  return '<div class="life-compare">' + state.compare.map((stage, index) => {
    const which = index === 0 ? 'first' : 'second';
    return '<div>' + display(stage) + '<div class="activity-actions" role="group" aria-label="Choose the ' + which
      + ' stage">' + choices('compare-' + which, stage, frogStages) + '</div></div>';
  }).join('') + '</div>';
}

function stageRow(row, label, capacity = row.length) {
  return '<ol class="sequence-row life-sequence" aria-label="' + label + '">'
    + row.map((stage) => '<li data-life-piece="' + stage + '">' + picture(stage)
      + '<span class="visually-hidden">' + names[stage] + '</span></li>').join('')
    + '<li class="empty-slot" aria-hidden="true">+</li>'.repeat(capacity - row.length) + '</ol>';
}

function rebuildView(state) {
  return stageRow(state.sequence, 'Your life-cycle sequence', frogStages.length)
    + '<div class="activity-actions" role="group" aria-label="Life-cycle sequence pictures">'
    + choices('sequence-add', undefined, buildChoices, state.sequence.length === frogStages.length)
    + button('Undo stage', 'life-undo', 'data-life="sequence-undo"' + disabled(!state.sequence.length))
    + button('Show usual order', 'life-reference', 'data-life="sequence-reference"' + pressed(state.showOrder))
    + '</div>' + (state.showOrder ? stageRow(frogStages, 'Usual order') : '');
}

export function lifeCycleView(state) {
  const modes = { time: ['◷', 'Model time'], compare: ['▥', 'Compare stages'], rebuild: ['▤', 'Build the order'] };
  const render = { time: timeView, compare: compareView, rebuild: rebuildView };
  return '<div class="activity-actions" role="group" aria-label="Life-cycle activities">'
    + Object.entries(modes).map(([mode, [symbol, label]]) => button(
      '<span aria-hidden="true">' + symbol + '</span>' + label, 'life-mode-' + mode,
      'data-life="view" data-value="' + mode + '"' + pressed(state.view === mode)
    )).join('') + '</div>' + render[state.view](state);
}
