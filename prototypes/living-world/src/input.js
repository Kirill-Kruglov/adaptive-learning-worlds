import { scenePoint } from './state.js';

const directions = { ArrowLeft: [-32, 0], ArrowRight: [32, 0], ArrowUp: [0, -32], ArrowDown: [0, 32] };

export function bindTap(button, activate) {
  let touch;
  let handledAt = -Infinity;
  button.addEventListener('pointerdown', (event) => {
    if (event.pointerType === 'touch' && event.isPrimary) {
      touch = { id: event.pointerId, x: event.clientX, y: event.clientY };
    }
  });
  button.addEventListener('pointerup', (event) => {
    if (touch?.id !== event.pointerId) return;
    const travelled = Math.hypot(event.clientX - touch.x, event.clientY - touch.y);
    touch = undefined;
    if (travelled > 12 || !button.contains(document.elementFromPoint(event.clientX, event.clientY))) return;
    handledAt = performance.now();
    activate(event);
  });
  const cancel = (event) => {
    if (touch?.id === event.pointerId) touch = undefined;
  };
  button.addEventListener('pointercancel', cancel);
  button.addEventListener('lostpointercapture', cancel);
  button.addEventListener('click', (event) => {
    // Touch already activated on release. Keep native mouse and keyboard activation.
    if (event.pointerType === 'touch' || event.sourceCapabilities?.firesTouchEvents) return;
    if (!event.pointerType && event.detail && performance.now() - handledAt < 450) return;
    activate(event);
  });
}

export function bindSceneInputs(scene, dispatch, readState) {
  const leaf = scene.querySelector('#leaf-target');
  const point = (event) => scenePoint(event.clientX, event.clientY, scene.getBoundingClientRect());
  let start;

  bindTap(scene.querySelector('#frog-target'), () => {
    if (!readState().drag) dispatch({ type: 'tap-frog' });
  });
  bindTap(scene.querySelector('#water-target'), (event) => {
    if (readState().drag) return;
    if (event.type === 'click' && event.detail === 0) {
      dispatch({ type: 'tap-water', input: 'non_pointer' });
    } else {
      dispatch({ type: 'tap-water', ...point(event) });
    }
  });

  leaf.addEventListener('pointerdown', (event) => {
    if (event.button !== 0 || start) return;
    leaf.setPointerCapture(event.pointerId);
    start = { id: event.pointerId, x: event.clientX, y: event.clientY, moved: false };
    dispatch({ type: 'begin-drag', id: start.id, ...point(event) });
  });
  const move = (event) => {
    if (start?.id !== event.pointerId) return;
    start.moved ||= Math.hypot(event.clientX - start.x, event.clientY - start.y) >= 5;
    if (start.moved) dispatch({ type: 'move-drag', id: start.id, ...point(event) });
  };
  leaf.addEventListener('pointermove', move);
  leaf.addEventListener('pointerup', (event) => {
    if (start?.id !== event.pointerId) return;
    move(event);
    start = undefined;
    dispatch({ type: 'end-drag', id: event.pointerId });
  });
  const cancelDrag = () => {
    if (!start) return;
    const { id } = start;
    start = undefined;
    dispatch({ type: 'cancel-drag', id });
    if (leaf.hasPointerCapture(id)) leaf.releasePointerCapture(id);
  };
  const cancelPointer = (event) => {
    if (start?.id === event.pointerId) cancelDrag();
  };
  leaf.addEventListener('pointercancel', cancelPointer);
  leaf.addEventListener('lostpointercapture', cancelPointer);
  window.addEventListener('blur', cancelDrag);
  window.addEventListener('pagehide', cancelDrag);
  document.addEventListener('visibilitychange', () => {
    if (document.visibilityState === 'hidden') cancelDrag();
  });
  leaf.addEventListener('keydown', (event) => {
    const step = directions[event.key];
    if (!step) return;
    event.preventDefault();
    dispatch({ type: 'nudge-leaf', dx: step[0], dy: step[1] });
  });
}
