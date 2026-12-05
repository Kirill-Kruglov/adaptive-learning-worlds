export const bounds = Object.freeze({ width: 2400, height: 1460 });
export const mapCenter = Object.freeze({ x: bounds.width / 2, y: bounds.height / 2 });

const clamp = (value, min, max) => Math.max(min, Math.min(max, value));

export function zoomLimits(viewport) {
  const fit = Math.min(viewport.width / bounds.width, viewport.height / bounds.height);
  return { min: fit, max: Math.max(1, fit * 2.5) };
}

export function constrain(camera, viewport) {
  const limits = zoomLimits(viewport);
  const zoom = clamp(camera.zoom, limits.min, limits.max);
  const halfX = Math.min(bounds.width / 2, viewport.width / zoom / 2);
  const halfY = Math.min(bounds.height / 2, viewport.height / zoom / 2);
  return {
    x: clamp(camera.x, halfX, bounds.width - halfX),
    y: clamp(camera.y, halfY, bounds.height - halfY),
    zoom,
  };
}

export function toWorld(camera, viewport, { x, y }) {
  return { x: camera.x + (x - viewport.width / 2) / camera.zoom, y: camera.y + (y - viewport.height / 2) / camera.zoom };
}

export function toScreen(camera, viewport, { x, y }) {
  return { x: (x - camera.x) * camera.zoom + viewport.width / 2, y: (y - camera.y) * camera.zoom + viewport.height / 2 };
}

export function positionGesture(camera, viewport, from, to, factor = 1) {
  const point = toWorld(camera, viewport, from);
  const limits = zoomLimits(viewport);
  const zoom = clamp(camera.zoom * factor, limits.min, limits.max);
  return constrain({
    x: point.x - (to.x - viewport.width / 2) / zoom,
    y: point.y - (to.y - viewport.height / 2) / zoom,
    zoom,
  }, viewport);
}

export function overview(viewport) {
  return { ...mapCenter, zoom: zoomLimits(viewport).min };
}
