const dragThreshold = 9;
const point = (event, surface) => {
  const box = surface.getBoundingClientRect();
  return { x: event.clientX - box.left, y: event.clientY - box.top };
};
const distance = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const midpoint = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });

// A second pointer or a drag suppresses the tap for the entire gesture.
export function installGestures(surface, { transform, select, settle }) {
  const active = new Map();
  let moved = false;

  surface.addEventListener('pointerdown', (event) => {
    if (event.button !== 0 || active.size >= 2) return;
    const position = point(event, surface);
    active.set(event.pointerId, { start: position, position });
    if (active.size === 2) moved = true;
    surface.setPointerCapture(event.pointerId);
  });

  surface.addEventListener('pointermove', (event) => {
    const pointer = active.get(event.pointerId);
    if (!pointer) return;
    const next = point(event, surface);
    const previous = pointer.position;
    const other = [...active.entries()].find(([id]) => id !== event.pointerId)?.[1]?.position;
    if (other) {
      transform(midpoint(previous, other), midpoint(next, other), distance(next, other) / Math.max(1, distance(previous, other)));
    } else {
      const wasMoving = moved;
      moved ||= distance(next, pointer.start) > dragThreshold;
      if (moved) transform(wasMoving ? previous : pointer.start, next, 1);
    }
    pointer.position = next;
  });

  function finish(event, cancelled) {
    const pointer = active.get(event.pointerId);
    if (!pointer) return;
    active.delete(event.pointerId);
    moved ||= cancelled;
    if (!active.size) {
      const end = point(event, surface);
      if (!moved && distance(pointer.start, end) <= dragThreshold) select(end);
      settle();
      moved = false;
    }
  }

  surface.addEventListener('pointerup', (event) => finish(event, false));
  surface.addEventListener('pointercancel', (event) => finish(event, true));
  surface.addEventListener('lostpointercapture', (event) => finish(event, true));
  surface.addEventListener('wheel', (event) => {
    if (event.ctrlKey || event.metaKey) return;
    event.preventDefault();
    const position = point(event, surface);
    const direction = Math.sign(event.deltaY);
    transform(position, position, 1.15 ** -direction);
    settle();
  }, { passive: false });
}

// Some touch browsers suppress the first compatibility click after a captured pan.
// Handle a stationary primary touch directly on the map controls and deduplicate its click.
export function installTouchButtons(surface) {
  let touch;
  let activated;
  surface.addEventListener('pointerdown', (event) => {
    const button = event.target.closest('button');
    if (event.pointerType !== 'touch' || !event.isPrimary || !button) return;
    touch = { button, id: event.pointerId, x: event.clientX, y: event.clientY };
  });
  surface.addEventListener('pointermove', (event) => {
    if (touch?.id === event.pointerId && Math.hypot(event.clientX - touch.x, event.clientY - touch.y) > dragThreshold) {
      touch = undefined;
    }
  });
  surface.addEventListener('pointercancel', (event) => {
    if (touch?.id === event.pointerId) touch = undefined;
  });
  surface.addEventListener('pointerup', (event) => {
    const pending = touch;
    touch = undefined;
    if (!pending || pending.id !== event.pointerId || !pending.button.contains(event.target)) return;
    if (Math.hypot(event.clientX - pending.x, event.clientY - pending.y) > dragThreshold) return;
    const box = pending.button.getBoundingClientRect();
    if (event.clientX < box.left || event.clientX > box.right || event.clientY < box.top || event.clientY > box.bottom) return;
    activated = { button: pending.button, id: event.pointerId, at: event.timeStamp };
    pending.button.click();
  });
  surface.addEventListener('click', (event) => {
    if (activated && event.isTrusted && event.detail > 0 && activated.button.contains(event.target) &&
        event.timeStamp - activated.at < 500 &&
        (event.pointerId === activated.id || event.sourceCapabilities?.firesTouchEvents)) {
      event.stopImmediatePropagation();
      activated = undefined;
    }
  }, { capture: true });
}
