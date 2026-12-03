import { allowsCondition, distances, spreads } from './activities/pond.js';
import { tokenById } from './map.js';
import { lampLit, nestReady, slotMark, slots } from './world.js';

export const icon = (name, glyph) => '<i class="symbol ' + name + '" aria-hidden="true">' + glyph + '</i>';
export const mark = (kind) => '<i class="token-mark ' + kind + '" aria-hidden="true"></i>';
const checked = (value) => ' aria-pressed="' + Boolean(value) + '"';
const inactive = (value) => value ? ' disabled' : '';
const nameOf = (kind) => kind === 'leaf' ? 'Leaf' : 'Wave';

function birdView(world, selected) {
  const ready = nestReady(world);
  return '<div class="activity-scene bird-scene" data-nest-ready="' + ready + '">'
    + '<div class="branch-art" aria-hidden="true"><span class="nest-art"></span><span class="bird-art"></span></div>'
    + '<div class="nest-model"><p class="activity-copy">Play with paper tokens. Put alike marks together in the pretend nest.</p>'
    + '<div class="nest-groups" aria-label="Two pairs of matching spaces">'
    + ['leaf', 'wave'].map((kind) => '<div class="nest-group" role="group" aria-label="' + nameOf(kind) + ' pair">'
      + mark(kind) + '<div class="slots">' + slots.filter((slot) => slotMark(slot) === kind).map((slot) => {
        const id = world.bird.placements[slot];
        const position = slot.endsWith('-a') ? 'first' : 'second';
        const item = id && tokenById.get(id);
        const label = item ? 'Take ' + nameOf(item.mark).toLowerCase() + ' token from ' + position + ' ' + kind + ' space'
          : 'Place token in ' + position + ' ' + kind + ' space';
        return '<button type="button" class="nest-slot" data-key="' + slot + '" data-slot="' + slot + '" aria-label="' + label
          + '" data-filled="' + Boolean(id) + '" data-armed="' + Boolean(selected && !id) + '">'
          + (item ? '<span class="paper-token">' + mark(item.mark) + '</span>' : mark(kind)) + '</button>';
      }).join('') + '</div></div>').join('') + '</div>'
    + '<p class="activity-copy" aria-live="polite">' + (ready ? 'The bird has moved closer to the nest.'
      : selected ? 'Choose a space for your token.' : 'Choose a token from your basket.') + '</p>'
    + '<div class="activity-actions"><button data-garden>Visit garden</button><button data-replay>Replay nest</button></div>'
    + '</div></div>';
}

const pondLabels = {
  near: 'Near', far: 'Far', farther: 'Farther', short: 'Short spread', wide: 'Wide spread',
  reach: 'Reaches the leaf', miss: 'Stops short of the leaf',
};

function pondChoices(state, name, values) {
  return '<div class="activity-actions" role="group" aria-label="' + (name === 'spread' ? 'Ripple spread' : 'Ripple distance') + '">'
    + values.map(([value, cue]) => '<button data-pond="condition" data-condition="' + name + '" data-value="' + value
      + '" data-key="' + name + '-' + value + '"' + checked(state.conditions[name] === value)
      + inactive(!allowsCondition(state, name, value)) + '>' + icon('ripple-icon', cue) + pondLabels[value] + '</button>').join('')
    + '</div>';
}

function predictionMark(value) {
  return '<span class="prediction-mark" data-mark="' + value + '" aria-hidden="true"><b></b><i></i></span>';
}

function pondView(pond) {
  const newest = pond.showing ? pond.trials.at(-1) : null;
  const target = 63;
  const plotWidth = 320;
  const source = target - distances[pond.conditions.distance] / plotWidth * 100;
  const diameter = spreads[pond.conditions.spread] / plotWidth * 200;
  return '<div class="activity-scene pond-scene"><div class="pond-illustration" data-distance="' + pond.conditions.distance
    + '" data-spread="' + pond.conditions.spread + '" data-test="' + (newest?.outcome ?? '')
    + '" style="--target:' + target + '%;--source:' + source + '%;--reach:' + diameter + '%" aria-hidden="true">'
    + '<span class="pond-target"></span><span class="pond-ring"></span><span class="pond-source"></span></div>'
    + '<div class="pond-tools"><p class="activity-copy">Choose a place and a spread. See what reaches the floating leaf.</p>'
    + pondChoices(pond, 'distance', [['near', '•◈'], ['far', '• ◈'], ['farther', '• ◈']])
    + pondChoices(pond, 'spread', [['short', '○'], ['wide', '◎']])
    + '<div class="activity-actions" role="group" aria-label="Optional prediction">'
    + ['reach', 'miss'].map((value) => '<button data-pond="predict" data-value="' + value + '" data-key="predict-' + value
      + '" aria-label="' + pondLabels[value] + '"' + checked(pond.prediction === value) + inactive(pond.showing)
      + '>' + predictionMark(value) + '</button>').join('')
    + '<button data-pond="predict" data-key="clear-prediction"' + inactive(pond.prediction == null) + '>Clear prediction</button></div>'
    + '<div class="activity-actions"><button data-pond="run" data-key="run-pond"' + inactive(pond.showing) + '>Make a ripple</button>'
    + '<button data-pond="repeat" data-key="repeat-pond"' + inactive(!pond.showing) + '>Try again</button>'
    + '<button data-pond="clear" data-key="clear-pond"' + inactive(!pond.trials.length) + '>Clear tests</button></div>'
    + '<div class="pond-results" aria-live="polite">' + pond.trials.map(({ conditions, prediction, outcome }) =>
      '<figure><figcaption>' + pondLabels[conditions.distance] + ' · ' + pondLabels[conditions.spread] + '</figcaption>'
      + (prediction ? '<span>Chosen ' + predictionMark(prediction) + pondLabels[prediction] + '</span>' : '')
      + '<span data-outcome="' + outcome + '">Model ' + predictionMark(outcome) + pondLabels[outcome] + '</span></figure>'
    ).join('') + '</div></div></div>';
}

function circuitView(world) {
  return '<div class="activity-scene circuit-scene" data-lamp-lit="' + lampLit(world) + '">'
    + '<div class="lantern-art" aria-hidden="true"><span></span></div><div class="circuit-model">'
    + '<p class="activity-copy">This is a make-believe lantern. Try joining the tiles, then try the switch.</p>'
    + '<div class="circuit-row" role="group" aria-label="Lantern connections">'
    + world.circuit.pieces.map((part, index) => '<button data-piece="' + index + '" data-key="wire-' + index
      + '" aria-label="Connection ' + (index + 1) + ', ' + (part ?? 'empty') + '" class="wire" data-kind="' + (part ?? 'empty') + '">'
      + (part === 'link' ? '━' : part === 'gap' ? '╴╶' : '+') + '</button>').join('') + '</div>'
    + '<div class="activity-actions"><button data-switch data-key="lamp-switch"' + checked(world.circuit.switchOn) + '>Switch</button>'
    + '<button data-clear-circuit data-key="clear-circuit">Clear tiles</button></div>'
    + '<p class="activity-copy" aria-live="polite">' + (lampLit(world) ? 'The pretend lantern is glowing.' : 'The pretend lantern is dark.') + '</p></div></div>';
}

export const labels = { bird: 'The bird nest', pond: 'Water’s edge', circuit: 'Lantern workshop' };
export function activityView(mode, world, selected) {
  if (mode === 'bird') return birdView(world, selected);
  if (mode === 'pond') return pondView(world.pond);
  return circuitView(world);
}

export function inventoryView(world, selected) {
  if (!world.inventory.length) return '<span class="basket-empty">The basket is empty.</span>';
  return world.inventory.map((id) => {
    const { mark: kind } = tokenById.get(id);
    return '<button class="paper-token" type="button" data-token="' + id + '" data-key="' + id
      + '" aria-label="' + nameOf(kind) + ' token"' + checked(selected === id) + '>' + mark(kind) + '</button>';
  }).join('');
}
