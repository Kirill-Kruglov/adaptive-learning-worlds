// The controlled comparison from PR #20, with local presentation-independent data.
export const distances = Object.freeze({ near: 32, far: 86, farther: 150 });
export const spreads = Object.freeze({ short: 69, wide: 108 });
export const makePond = () => ({ conditions: { distance: 'near', spread: 'wide' }, prediction: null, trials: [], showing: false });
const values = { distance: distances, spread: spreads };

export function allowsCondition(state, name, value) {
  if (!Object.hasOwn(values, name) || !Object.hasOwn(values[name], value)) return false;
  const previous = state.trials.at(-1)?.conditions;
  const next = { ...state.conditions, [name]: value };
  return !previous || Object.keys(values).filter((key) => next[key] !== previous[key]).length <= 1;
}

export function pondOutcome({ distance, spread }) {
  return distances[distance] <= spreads[spread] ? 'reach' : 'miss';
}

export function changePond(state, { type, name, value }) {
  if (type === 'condition' && allowsCondition(state, name, value) && state.conditions[name] !== value) {
    return { ...state, conditions: { ...state.conditions, [name]: value }, prediction: null, showing: false };
  }
  if (type === 'predict' && !state.showing && ['reach', 'miss', null].includes(value)) return { ...state, prediction: value };
  if (type === 'run' && !state.showing) {
    const trial = { conditions: state.conditions, prediction: state.prediction, outcome: pondOutcome(state.conditions) };
    return { ...state, trials: [...state.trials.slice(-1), trial], prediction: null, showing: true };
  }
  if (type === 'repeat') return { ...state, prediction: null, showing: false };
  if (type === 'clear') return makePond();
  return state;
}
