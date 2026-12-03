import { activityArt, routeReeds } from '../art.js';
import { button, disabled, image, pressed } from './controls.js';
import { directionOf, routeBoard, routePoint } from './routes.js';

const arrows = { left: '←', right: '→', up: '↑', down: '↓', turn: '↱' };
const reasons = {
  turn: 'This game route needs a turn on a pad or stone.',
  distance: 'The next landing is beyond this game hop.',
  reeds: 'The game route stops at the reeds.',
};
const surfaces = { lily_pad: 'Lily pad', stone: 'Stone' };

function cellLabel(cell, kind, index) {
  const { x, y } = routePoint(cell);
  return 'Row ' + (y + 1) + ', column ' + (x + 1) + ', ' + kind + (index < 0 ? '' : ', route step ' + (index + 1));
}

function routeCell(state, cell) {
  const index = state.row.findIndex((entry) => entry.cell === cell);
  const piece = state.row[index];
  const reed = routeBoard.obstacles.includes(cell);
  const start = cell === routeBoard.start;
  const goal = cell === routeBoard.landing;
  const visited = state.result?.visited.find((move) => move.cell === cell);
  const planned = piece && directionOf(state.row[index - 1]?.cell ?? routeBoard.start, cell);
  const actor = state.result ? state.result.at === cell : start;
  const blocked = state.result?.blockedAt === cell;
  const terrain = start ? 'start' : goal ? 'landing' : reed ? 'reeds' : piece ? surfaces[piece.kind] : 'open water';
  const label = cellLabel(cell, terrain, index) + (planned ? ', planned direction ' + planned : '');
  let art = reed ? image(routeReeds) : piece ? image(activityArt[piece.kind]) : '';
  if (goal) art += '<span class="route-landing" aria-hidden="true">⌂</span>';
  if (actor) art += '<span class="route-actor">' + image(activityArt.frog) + '</span>';
  const direction = visited?.direction ?? planned;
  if (direction) art += '<span class="route-arrow" aria-hidden="true">' + arrows[direction] + '</span>';
  return '<button type="button" class="route-cell" data-key="route-cell-' + cell + '" data-route="place" data-value="' + cell
    + '" aria-label="' + label + '" data-visited="' + Boolean(visited) + '" data-blocked="' + Boolean(blocked)
    + '" data-terrain="' + (reed ? 'reeds' : piece ? piece.kind : goal ? 'landing' : start ? 'start' : 'water')
    + '" aria-disabled="' + Boolean(start || goal || reed || piece) + '">' + art + '</button>';
}

export function routeView(state) {
  const result = state.result;
  const path = result?.visited.map(({ direction, distance }) => arrows[direction] + ' ' + distance).join(' · ');
  const readablePath = result?.visited.map(({ direction, distance }) => direction + ' ' + distance).join(', ');
  return '<p class="activity-note">Make a route across the pond. These are make-believe frog hops.</p>'
    + '<div class="activity-actions" role="group" aria-label="Build with">'
    + Object.entries(surfaces).map(([kind, label]) => button(image(activityArt[kind]), 'surface-' + kind,
      'data-route="surface" data-value="' + kind + '" aria-label="' + label + '"' + pressed(state.surface === kind)
    )).join('') + '</div>'
    + '<div class="route-board" role="group" aria-label="Stepping-stone board">'
    + Array.from({ length: routeBoard.rows * routeBoard.columns }, (_, cell) => routeCell(state, cell)).join('') + '</div>'
    + '<div class="activity-actions" role="group" aria-label="Game hop range and route controls">'
    + button('<span aria-hidden="true">↦</span>Near hop', 'route-near', 'data-route="reach" data-value="1"' + pressed(state.reach === 1))
    + button('<span aria-hidden="true">⟶</span>Far hop', 'route-far', 'data-route="reach" data-value="2"' + pressed(state.reach === 2))
    + button('Undo landing', 'route-undo', 'data-route="undo"' + disabled(!state.row.length))
    + button('Clear route', 'route-clear', 'data-route="clear"' + disabled(!state.row.length && !result))
    + button('Try route', 'route-test', 'data-route="test"') + '</div>'
    + '<p class="activity-note" role="status">' + (result ? reasons[result.stop] ?? 'The frog reached the landing in this game.' : '') + '</p>'
    + (path ? '<p class="route-trace" role="img" aria-label="Travelled ' + readablePath + '">' + path + '</p>' : '');
}

export function routeArrowTarget(cell, key) {
  const { x, y } = routePoint(cell);
  const offsets = { ArrowUp: [0, -1], ArrowDown: [0, 1], ArrowLeft: [-1, 0], ArrowRight: [1, 0] };
  const [dx, dy] = offsets[key] ?? [0, 0];
  const targetX = x + dx;
  const targetY = y + dy;
  if (targetX < 0 || targetX >= routeBoard.columns || targetY < 0 || targetY >= routeBoard.rows) return cell;
  return targetY * routeBoard.columns + targetX;
}
