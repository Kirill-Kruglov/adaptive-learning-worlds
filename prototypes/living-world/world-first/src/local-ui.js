export function bindReturnGesture(surface, allowed, onReturn) {
  const pointers = new Map();
  let latched = false;
  const clear = () => { pointers.clear(); latched = false; };
  surface.addEventListener('pointerdown', (event) => {
    if (event.pointerType !== 'touch' || event.target.closest('button, input, select, [data-inventory]') || !allowed()) return;
    pointers.set(event.pointerId, { x: event.clientX, y: event.clientY, dx: 0 });
    surface.setPointerCapture(event.pointerId);
  });
  surface.addEventListener('pointermove', (event) => {
    const start = pointers.get(event.pointerId);
    if (!start || latched || pointers.size !== 2) return;
    start.dx = event.clientX - start.x;
    start.dy = event.clientY - start.y;
    if ([...pointers.values()].every(({ dx, dy }) => dx > 72 && Math.abs(dy) < 40)) {
      latched = true;
      onReturn();
    }
  });
  const release = (event) => { pointers.delete(event.pointerId); if (!pointers.size) clear(); };
  surface.addEventListener('pointerup', release);
  surface.addEventListener('pointercancel', clear);
  surface.addEventListener('lostpointercapture', release);
  window.addEventListener('blur', clear);
}

export function bindInventoryDrag(dock, ghost, canDrag, onDrop) {
  let drag;
  let lastDrop = -Infinity;
  function clear() {
    if (!drag) return;
    const current = drag;
    drag = undefined;
    ghost.hidden = true;
    if (dock.hasPointerCapture(current.pointer)) dock.releasePointerCapture(current.pointer);
  }
  dock.addEventListener('pointerdown', (event) => {
    if (drag) { clear(); return; }
    if (!canDrag() || event.button !== 0 || !event.isPrimary) return;
    const token = event.target.closest('[data-token]');
    if (!token) return;
    drag = { pointer: event.pointerId, id: token.dataset.token, html: token.innerHTML,
      x: event.clientX, y: event.clientY, moved: false };
  });
  window.addEventListener('pointerdown', (event) => {
    if (drag && event.pointerId !== drag.pointer) clear();
  }, { capture: true });
  window.addEventListener('pointermove', (event) => {
    if (drag?.pointer !== event.pointerId) return;
    if (!drag.moved && Math.hypot(event.clientX - drag.x, event.clientY - drag.y) < 7) return;
    if (!drag.moved) {
      drag.moved = true;
      ghost.innerHTML = drag.html;
      ghost.hidden = false;
      dock.setPointerCapture(event.pointerId);
    }
    ghost.style.transform = 'translate(' + event.clientX + 'px,' + event.clientY + 'px)';
  });
  window.addEventListener('pointerup', (event) => {
    if (drag?.pointer !== event.pointerId) return;
    const { id, moved } = drag;
    const slot = moved && document.elementFromPoint(event.clientX, event.clientY)?.closest('[data-slot]');
    clear();
    if (moved) lastDrop = performance.now();
    if (slot) onDrop(id, slot.dataset.slot);
  });
  window.addEventListener('pointercancel', clear);
  dock.addEventListener('lostpointercapture', clear);
  window.addEventListener('blur', clear);
  return {
    clear,
    active() { return Boolean(drag); },
    ignoreClick(event) { return event.detail !== 0 && performance.now() - lastDrop < 280; },
  };
}
