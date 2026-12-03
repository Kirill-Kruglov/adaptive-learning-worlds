export const routeBoard = Object.freeze({
  columns: 5, rows: 4, start: 5, landing: 14,
  obstacles: Object.freeze([7, 12]),
});

export function initialRoute() {
  return { row: [], surface: 'lily_pad', reach: 2, result: null };
}

export function routePoint(cell) {
  return { x: cell % routeBoard.columns, y: Math.floor(cell / routeBoard.columns) };
}

export function directionOf(from, to) {
  const a = routePoint(from);
  const b = routePoint(to);
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  if (dx && dy) return 'turn';
  return dx > 0 ? 'right' : dx < 0 ? 'left' : dy > 0 ? 'down' : 'up';
}

function moveBetween(from, to, reach) {
  const a = routePoint(from);
  const b = routePoint(to);
  const dx = b.x - a.x;
  const dy = b.y - a.y;
  const distance = Math.abs(dx) + Math.abs(dy);
  const direction = directionOf(from, to);
  if (direction === 'turn') return { stop: direction };
  if (distance > reach) return { stop: 'distance' };
  const stride = Math.sign(dx) || Math.sign(dy) * routeBoard.columns;
  for (let cell = from + stride; cell !== to; cell += stride) {
    if (routeBoard.obstacles.includes(cell)) return { stop: 'reeds' };
  }
  return { direction, distance };
}

export function testRoute(row, reach) {
  const visited = [];
  let current = routeBoard.start;
  for (const next of [...row.map(({ cell }) => cell), routeBoard.landing]) {
    const move = moveBetween(current, next, reach);
    if (move.stop) return { visited, at: current, blockedAt: next, stop: move.stop };
    visited.push({ cell: next, ...move });
    current = next;
  }
  return { visited, at: current, stop: null };
}

export function changeRoute(state, { type, value }) {
  switch (type) {
    case 'surface':
      return ['stone', 'lily_pad'].includes(value) ? { ...state, surface: value } : state;
    case 'reach':
      return [1, 2].includes(value) ? { ...state, reach: value, result: null } : state;
    case 'place': {
      const cell = value;
      if (!Number.isInteger(cell) || cell < 0 || cell >= routeBoard.columns * routeBoard.rows
        || [routeBoard.start, routeBoard.landing, ...routeBoard.obstacles].includes(cell)
        || state.row.some((item) => item.cell === cell)) return state;
      return { ...state, row: [...state.row, { cell, kind: state.surface }], result: null };
    }
    case 'undo':
      return state.row.length ? { ...state, row: state.row.slice(0, -1), result: null } : state;
    case 'clear':
      return { ...state, row: [], result: null };
    case 'test':
      return { ...state, result: testRoute(state.row, state.reach) };
    default:
      return state;
  }
}
