import { clamp, map, places } from './map.js';

export const startingCamera = Object.freeze({ x: places.garden.x, y: places.garden.y, zoom: 0.85 });

export function boundCamera(camera, view) {
  const min = Math.min(1.65, Math.max(0.46, view.width / map.width, view.height / map.height));
  const zoom = clamp(camera.zoom, min, 1.65);
  const insetX = Math.min(map.width / 2, view.width / (zoom * 2));
  const insetY = Math.min(map.height / 2, view.height / (zoom * 2));
  return { x: clamp(camera.x, insetX, map.width - insetX), y: clamp(camera.y, insetY, map.height - insetY), zoom };
}

export function worldToScreen(point, camera, view) {
  return {
    x: (point.x - camera.x) * camera.zoom + view.width / 2,
    y: (point.y - camera.y) * camera.zoom + view.height / 2,
  };
}

export function screenToWorld(point, camera, view) {
  return {
    x: camera.x + (point.x - view.width / 2) / camera.zoom,
    y: camera.y + (point.y - view.height / 2) / camera.zoom,
  };
}

export function panCamera(camera, view, dx, dy) {
  return boundCamera({ ...camera, x: camera.x - dx / camera.zoom, y: camera.y - dy / camera.zoom }, view);
}

export function zoomCamera(camera, view, scale, before, after = before) {
  const anchor = screenToWorld(before, camera, view);
  const { zoom } = boundCamera({ ...camera, zoom: camera.zoom * scale }, view);
  return boundCamera({
    zoom,
    x: anchor.x - (after.x - view.width / 2) / zoom,
    y: anchor.y - (after.y - view.height / 2) / zoom,
  }, view);
}
