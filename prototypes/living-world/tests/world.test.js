import assert from 'node:assert/strict';
import test from 'node:test';
import { bounds, constrain, overview, positionGesture, toScreen, toWorld } from '../src/world/camera.js';
import { initialTrail, trailAction } from '../src/world/inventory.js';
import { objects, pick } from '../src/world/places.js';
import { decodeSave } from '../src/world/save.js';
import { changeCircuit, initialCircuit, lampIsLit } from '../src/world/workshop.js';
import { changeResearch, initialResearch } from '../src/world/water/activities/research.js';

test('camera round-trips a point, keeps a pinch anchor, and clamps to the world', () => {
  const viewport = { width: 900, height: 600 };
  const camera = constrain({ x: 1300, y: 760, zoom: .66 }, viewport);
  const screen = { x: 430, y: 282 };
  const world = toWorld(camera, viewport, screen);
  const same = toScreen(camera, viewport, world);
  assert.ok(Math.abs(same.x - screen.x) < 1e-8 && Math.abs(same.y - screen.y) < 1e-8);
  const target = { x: 480, y: 292 };
  const resized = positionGesture(camera, viewport, screen, target, 1.32);
  const anchored = toScreen(resized, viewport, world);
  assert.ok(Math.abs(anchored.x - target.x) < 1e-8 && Math.abs(anchored.y - target.y) < 1e-8);
  const clamped = constrain({ x: -1000, y: 2000, zoom: 1 }, viewport);
  assert.deepEqual(clamped, { x: 450, y: bounds.height - 300, zoom: 1 });
  assert.equal(overview(viewport).zoom, 900 / bounds.width);
});

test('world hit geometry picks the authored objects independently of the presentation', () => {
  for (const entry of objects) assert.equal(pick(entry)?.id, entry.id);
  assert.equal(pick({ x: 5, y: 15 }), undefined);
});

test('berries go only to the basket and paper tokens go only to the chime', () => {
  const empty = initialTrail();
  const berries = trailAction(empty, 'garden.berries');
  assert.equal(berries.trail.berry, 'carried');
  const withBerry = trailAction(berries.trail, 'grove.nest', 'berry');
  assert.equal(withBerry.trail.berry, 'carried');
  assert.equal(withBerry.effect, undefined);
  const collected = trailAction(withBerry.trail, 'garden.token.wave');
  const rung = trailAction(collected.trail, 'grove.nest', 'wave');
  assert.equal(rung.effect, 'wave');
  assert.deepEqual(rung.trail, { berry: 'carried', leaf: 'source', wave: 'placed' });
  const returned = trailAction(rung.trail, 'garden.basket');
  assert.equal(returned.trail.berry, 'placed');
  assert.equal(trailAction(returned.trail, 'garden.berries').trail, returned.trail);
  assert.deepEqual(initialTrail(), empty);
});

test('the library model compares one changed condition and keeps the latest two trials', () => {
  let state = changeResearch(initialResearch(), { type: 'predict', value: 'reach' });
  state = changeResearch(state, { type: 'run' });
  assert.equal(state.trials[0].prediction, 'reach');
  assert.equal(state.trials[0].outcome, 'reach');
  state = changeResearch(state, { type: 'condition', name: 'distance', value: 'outside' });
  assert.equal(changeResearch(state, { type: 'condition', name: 'spread', value: 'short' }), state);
  state = changeResearch(state, { type: 'run' });
  assert.deepEqual(state.trials.map(({ outcome }) => outcome), ['reach', 'miss']);
});

test('circuit state responds to either bridge and the switch in either order', () => {
  let circuit = initialCircuit();
  for (const part of ['second', 'switch']) circuit = changeCircuit(circuit, part);
  assert.equal(lampIsLit(circuit), false);
  circuit = changeCircuit(circuit, 'first');
  assert.equal(lampIsLit(circuit), true);
  assert.equal(lampIsLit(changeCircuit(circuit, 'second')), false);
});

test('v1 save validates camera and activity records and rejects unknown versions', () => {
  const empty = decodeSave(null);
  const save = {
    ...empty, trailRun: 2, camera: { x: 1000, y: 700, zoom: .8 },
    trail: { berry: 'placed', leaf: 'carried', wave: 'source' },
    research: changeResearch(initialResearch(), { type: 'run' }),
  };
  assert.deepEqual(decodeSave(JSON.stringify(save)), save);
  assert.throws(() => decodeSave(JSON.stringify({ ...save, version: 8 })), /version/);
  const bad = decodeSave(JSON.stringify({ ...save, camera: { x: 3000 }, trail: { berry: 'fed' }, circuit: { first: 'yes' } }));
  assert.equal(bad.camera, null);
  assert.deepEqual(bad.trail, empty.trail);
  assert.deepEqual(bad.circuit, empty.circuit);
});
