import { button, disabled, pressed } from './controls.js';
import { canSetCondition } from './research.js';

const names = {
  near: 'Near', far: 'Far', outside: 'Farther', short: 'Short spread', wide: 'Wide spread',
  reach: 'Reaches the leaf', miss: 'Stops short of the leaf',
};
const distanceMarks = { near: '● ◆', far: '● ◆', outside: '● ◆' };
const spreadMarks = { short: '○', wide: '◎' };

const icon = (value) => '<span class="alpha-icon" aria-hidden="true">' + value + '</span>';
const outcomeMark = (value) => '<span class="research-mark" data-mark="' + value + '" aria-hidden="true"></span>';

function settings(state, name, marks) {
  return Object.entries(marks).map(([value, mark]) => button(icon(mark) + names[value], name + '-' + value,
    'data-research="condition" data-condition="' + name + '" data-value="' + value + '"'
    + pressed(state.conditions[name] === value) + disabled(!canSetCondition(state, name, value))
  )).join('');
}

function resultCard(trial, label) {
  const focus = label === 'Latest' ? ' tabindex="-1" data-key="research-outcome"' : '';
  return '<figure class="research-result" data-outcome="' + trial.outcome + '" aria-label="' + label + ' experiment"' + focus + '>'
    + '<figcaption><strong>' + label + '</strong> · ' + names[trial.conditions.distance] + ' · ' + names[trial.conditions.spread] + '</figcaption>'
    + (trial.prediction ? '<p>Chosen picture · ' + outcomeMark(trial.prediction) + names[trial.prediction] + '</p>' : '')
    + '<p>Model result · ' + outcomeMark(trial.outcome) + names[trial.outcome] + '</p></figure>';
}

export function researchView(state) {
  const trials = state.trials;
  return '<section class="alpha-section" aria-label="Water experiment">'
    + '<p class="activity-note">Choose a distance and a spread. Try again with one change or the same setup.</p>'
    + '<div class="activity-actions" role="group" aria-label="Experiment distance">' + settings(state, 'distance', distanceMarks) + '</div>'
    + '<div class="activity-actions" role="group" aria-label="Model ripple spread">' + settings(state, 'spread', spreadMarks) + '</div>'
    + '<p class="activity-note">What do you think will happen?</p><div class="activity-actions" role="group" aria-label="Optional ripple prediction">'
    + ['reach', 'miss'].map((value) => button(outcomeMark(value), 'predict-' + value,
      'data-research="predict" data-value="' + value + '" aria-label="' + names[value] + '"'
      + pressed(state.prediction === value) + disabled(state.showing))
    ).join('')
    + button('Clear prediction', 'research-clear-prediction', 'data-research="predict"' + disabled(!state.prediction))
    + '</div><div class="activity-actions">'
    + button('Run experiment', 'research-run', 'data-research="run"' + disabled(state.showing))
    + button('Repeat setup', 'research-repeat', 'data-research="repeat"' + disabled(!state.showing))
    + button('Reset experiments', 'research-reset', 'data-research="clear"' + disabled(!trials.length))
    + '</div><div class="research-history" aria-live="polite">'
    + trials.map((trial, index) => resultCard(trial, index === trials.length - 1 ? 'Latest' : 'Previous')).join('')
    + '</div></section>';
}
