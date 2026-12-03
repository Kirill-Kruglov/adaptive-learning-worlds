// The visible outer ellipse is also the contact boundary in this model.
const initialScale = 0.35;
const finalScale = 1.8;
const radiusX = 60;
const radiusY = 27;
const contactDuration = 220;
export const rippleDuration = 730;
export const stillDuration = 700;

export const rippleScale = (age) => initialScale + (finalScale - initialScale) * age / rippleDuration;

export function contactAge(source, target) {
  const scale = Math.hypot((target.x - source.x) / radiusX, (target.y - source.y) / radiusY);
  if (scale > finalScale) return Infinity;
  return Math.max(0, (scale - initialScale) * rippleDuration / (finalScale - initialScale));
}

export function projectRipple(ring, now, reduced) {
  const age = now - ring.at;
  const arrival = ring.target ? contactAge(ring, ring.target) : Infinity;
  const contact = reduced ? age : age - arrival;
  const touching = arrival < Infinity && contact >= 0 && contact < (reduced ? stillDuration : contactDuration);
  const duration = reduced ? stillDuration : rippleDuration;
  return {
    visible: age >= 0 && age < duration,
    scale: reduced ? finalScale : rippleScale(age),
    alpha: reduced ? 0.87 : 1 - age / duration,
    touching,
    lift: touching && !reduced ? Math.sin(Math.PI * contact / contactDuration) * 6 : 0,
  };
}
