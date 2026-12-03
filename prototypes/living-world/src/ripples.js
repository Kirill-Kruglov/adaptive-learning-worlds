// The visible outer ellipse is also the contact boundary in this model.
const initialScale = 0.35;
export const rippleSpreads = Object.freeze({ short: 1.15, wide: 1.8 });
const radiusX = 60;
const radiusY = 27;
const contactDuration = 220;
export const rippleDuration = 730;
export const stillDuration = 700;
const growth = (rippleSpreads.wide - initialScale) / rippleDuration;

export const rippleScale = (age, spread = 'wide') =>
  Math.min(rippleSpreads[spread], initialScale + growth * age);

export function contactAge(source, target, spread = 'wide') {
  const finalScale = rippleSpreads[spread];
  const scale = Math.hypot((target.x - source.x) / radiusX, (target.y - source.y) / radiusY);
  if (scale > finalScale) return Infinity;
  return Math.max(0, (scale - initialScale) / growth);
}

export function projectRipple(ring, now, reduced) {
  const age = now - ring.at;
  const spread = ring.spread ?? 'wide';
  const arrival = ring.target ? contactAge(ring, ring.target, spread) : Infinity;
  const contact = reduced ? age : age - arrival;
  const touching = arrival < Infinity && contact >= 0 && contact < (reduced ? stillDuration : contactDuration);
  const duration = reduced ? stillDuration : (rippleSpreads[spread] - initialScale) / growth;
  return {
    visible: age >= 0 && age < duration,
    scale: reduced ? rippleSpreads[spread] : rippleScale(age, spread),
    alpha: reduced ? 0.87 : 1 - age / duration,
    touching,
    lift: touching && !reduced ? Math.sin(Math.PI * contact / contactDuration) * 6 : 0,
  };
}
