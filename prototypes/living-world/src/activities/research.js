import { contactAge, rippleSpreads } from '../ripples.js';
import { distances } from './model.js';

export function initialResearch() {
  return { conditions: { distance: 'near', spread: 'wide' }, prediction: null, trials: [], showing: false };
}

const conditionValues = { distance: distances, spread: rippleSpreads };

export function canSetCondition(state, name, value) {
  if (!Object.hasOwn(conditionValues, name) || !Object.hasOwn(conditionValues[name], value)) return false;
  const previous = state.trials.at(-1)?.conditions;
  if (!previous) return true;
  const next = { ...state.conditions, [name]: value };
  return Object.keys(conditionValues).filter((key) => next[key] !== previous[key]).length <= 1;
}

export function outcomeFor({ distance, spread }) {
  return Number.isFinite(contactAge({ x: distances[distance], y: 0 }, { x: 0, y: 0 }, spread)) ? 'reach' : 'miss';
}

export function changeResearch(state, { type, name, value }) {
  switch (type) {
    case 'condition':
      return canSetCondition(state, name, value) && state.conditions[name] !== value
        ? { ...state, conditions: { ...state.conditions, [name]: value }, prediction: null, showing: false } : state;
    case 'predict':
      return ['reach', 'miss', null].includes(value) ? { ...state, prediction: value, showing: false } : state;
    case 'run': {
      if (state.showing) return state;
      const trial = { conditions: state.conditions, prediction: state.prediction, outcome: outcomeFor(state.conditions) };
      return { ...state, prediction: null, trials: [...state.trials.slice(-1), trial], showing: true };
    }
    case 'repeat':
      return { ...state, prediction: null, showing: false };
    case 'clear':
      return initialResearch();
    default:
      return state;
  }
}
