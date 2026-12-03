export const frogStages = Object.freeze(['frog_eggs', 'tadpole', 'froglet', 'adult_frog']);
export const buildChoices = Object.freeze(['froglet', 'frog_eggs', 'adult_frog', 'tadpole']);

export function initialLifeCycle() {
  return {
    stage: frogStages[0], view: 'time', compare: [frogStages[0], frogStages[1]],
    sequence: [], showOrder: false, prediction: undefined, revealed: false,
  };
}

export function followingStage(stage) {
  const index = frogStages.indexOf(stage);
  return index < 0 ? undefined : frogStages[index + 1];
}

export function changeLifeCycle(state, { type, value }) {
  switch (type) {
    case 'view':
      return ['time', 'compare', 'rebuild'].includes(value) ? { ...state, view: value } : state;
    case 'stage':
      return frogStages.includes(value) && state.stage !== value
        ? { ...state, stage: value, prediction: undefined, revealed: false } : state;
    case 'compare-first':
    case 'compare-second': {
      if (!frogStages.includes(value)) return state;
      const compare = state.compare.slice();
      compare[type === 'compare-first' ? 0 : 1] = value;
      return { ...state, compare };
    }
    case 'sequence-add':
      return frogStages.includes(value) && state.sequence.length < frogStages.length
        ? { ...state, sequence: [...state.sequence, value] } : state;
    case 'sequence-undo':
      return { ...state, sequence: state.sequence.slice(0, -1) };
    case 'sequence-reference':
      return { ...state, showOrder: !state.showOrder };
    case 'predict':
      return !state.revealed && followingStage(state.stage) && frogStages.includes(value)
        ? { ...state, prediction: value } : state;
    case 'reveal':
      return followingStage(state.stage) ? { ...state, revealed: true } : state;
    default:
      return state;
  }
}
