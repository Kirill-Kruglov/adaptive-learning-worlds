export const items = Object.freeze([
  { id: 'berry', label: 'Berries', icon: 'berries' },
  { id: 'leaf', label: 'Paper leaf', icon: 'leaf' },
  { id: 'wave', label: 'Paper wave', icon: 'wave' },
]);
export const initialTrail = () => ({ berry: 'source', leaf: 'source', wave: 'source' });

export function trailAction(trail, object, selected) {
  const collect = {
    'garden.berries': 'berry',
    'garden.token.leaf': 'leaf',
    'garden.token.wave': 'wave',
  };
  const item = collect[object];
  if (item) {
    if (trail[item] !== 'source') return { trail, message: 'You already picked this up.' };
    return {
      trail: { ...trail, [item]: 'carried' },
      selected: item,
      message: item === 'berry' ? 'Berries in your satchel. Bring them to the garden basket.' : 'Paper token in your satchel. Try it at the toy chime.',
    };
  }

  if (object === 'garden.basket') {
    if (trail.berry === 'placed') return { trail, message: 'The berries are in the garden basket.' };
    if (trail.berry !== 'carried') return { trail, message: 'Pick berries from the garden bush first.' };
    return { trail: { ...trail, berry: 'placed' }, selected: null, message: 'The berries are in the garden basket.' };
  }

  if (object === 'grove.nest') {
    if (selected === 'berry' && trail.berry === 'carried') {
      return { trail, message: 'Bring berries to the basket. The toy chime takes paper shapes.' };
    }
    const token = ['leaf', 'wave'].includes(selected) && trail[selected] === 'carried'
      ? selected
      : ['leaf', 'wave'].find((kind) => trail[kind] === 'carried');
    if (!token) return {
      trail,
      message: trail.leaf === 'placed' && trail.wave === 'placed'
        ? 'Both paper shapes are in the toy chime. Replay the trail to try again.'
        : 'The toy chime takes paper shapes from the garden.',
    };
    return {
      trail: { ...trail, [token]: 'placed' },
      selected: null,
      effect: token,
      message: token === 'leaf' ? 'One golden ring. The bird tilts its head.' : 'Two blue rings. The bird hops.',
    };
  }

  if (object === 'grove.bird') return { trail, effect: 'look', message: 'The bird tilts its head.' };
  return { trail };
}
