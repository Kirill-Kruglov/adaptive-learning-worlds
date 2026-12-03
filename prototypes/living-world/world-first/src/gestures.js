const threshold = 7;
const separation = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
const center = (a, b) => ({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 });

// One owner per gesture. A second pointer can interrupt a pending object move.
export function createArbiter() {
  const pointers = new Map();
  let mode = 'idle';
  let origin;
  let primary;

  return {
    start(pointer, hit) {
      if (pointers.has(pointer.id)) return;
      pointers.set(pointer.id, pointer);
      if (pointers.size === 1) {
        mode = 'pending';
        origin = { point: pointer, hit };
        primary = pointer.id;
        return { type: 'begin' };
      }
      if (pointers.size === 2) {
        const interrupted = mode === 'object';
        mode = 'multi';
        return interrupted ? { type: 'rollback-object' } : undefined;
      }
    },
    move(pointer) {
      if (!pointers.has(pointer.id)) return;
      const before = Array.from(pointers.values());
      const previous = pointers.get(pointer.id);
      pointers.set(pointer.id, pointer);
      if (mode === 'multi') {
        if (pointers.size !== 2) return;
        const after = Array.from(pointers.values());
        const startDistance = separation(...before);
        return { type: 'pinch', before: center(...before), after: center(...after),
          scale: startDistance >= 4 ? separation(...after) / startDistance : 1 };
      }
      if (pointer.id !== primary) return;
      if (mode === 'pending') {
        if (separation(pointer, origin.point) < threshold) return;
        mode = origin.hit === 'leaf' ? 'object' : 'pan';
        if (mode === 'pan') {
          return { type: 'pan', dx: pointer.x - origin.point.x, dy: pointer.y - origin.point.y };
        }
      }
      if (mode === 'object') return { type: 'preview-object', point: pointer, origin: origin.point };
      if (mode === 'pan') return { type: 'pan', dx: pointer.x - previous.x, dy: pointer.y - previous.y };
    },
    end(id) {
      if (!pointers.delete(id) || pointers.size) return;
      const finished = mode;
      mode = 'idle';
      if (finished === 'pending') return { type: 'tap', hit: origin.hit };
      return { type: finished === 'object' ? 'commit-object' : 'commit-camera' };
    },
    cancel() {
      if (mode === 'idle') return;
      pointers.clear();
      mode = 'idle';
      return { type: 'cancel' };
    },
  };
}
