export const initialCircuit = () => ({ first: false, second: false, switch: false });

export function changeCircuit(state, part) {
  if (!Object.hasOwn(state, part)) return state;
  return { ...state, [part]: !state[part] };
}

export function lampIsLit({ first, second, switch: closed }) {
  return first && second && closed;
}
