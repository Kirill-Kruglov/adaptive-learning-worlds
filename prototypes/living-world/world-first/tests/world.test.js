import { test } from 'node:test';
import assert from 'node:assert/strict';
import { boundCamera, panCamera, screenToWorld, worldToScreen, zoomCamera } from '../src/camera.js';
import { createArbiter } from '../src/gestures.js';
import { leafBounds, places, tokens } from '../src/map.js';
import { decodeSave, freshSave, readSave, writeSave } from '../src/save.js';
import { changeWorld, lampLit, makeWorld, nestReady, slots, tokenAvailable } from '../src/world.js';

const view = { width: 390, height: 520 };
const point = (id, x, y = 24) => ({ id, x, y });

test('camera preserves a moving pinch anchor and clamps panning to the world', () => {
  const camera = { ...places.pond, zoom: .85 };
  const anchor = { x: 110, y: 140 };
  const destination = { x: 145, y: 165 };
  const updated = zoomCamera(camera, view, 1.2, anchor, destination);
  const screen = worldToScreen(screenToWorld(anchor, camera, view), updated, view);
  assert.ok(Math.abs(screen.x - destination.x) < 1e-8);
  assert.ok(Math.abs(screen.y - destination.y) < 1e-8);
  const left = panCamera(camera, view, 10000, 10000);
  assert.equal(left.x, view.width / (left.zoom * 2));
  assert.equal(left.y, view.height / (left.zoom * 2));
  assert.equal(boundCamera({ ...camera, zoom: 4 }, view).zoom, 1.65);
});

test('dragging over a token pans but releasing a stationary token taps it', () => {
  const pointer = createArbiter();
  const id = tokens[0].id;
  assert.equal(pointer.start(point(1, 60), id).type, 'begin');
  assert.equal(pointer.move(point(1, 63)), undefined);
  assert.deepEqual(pointer.end(1), { type: 'tap', hit: id });
  pointer.start(point(1, 60), id);
  assert.deepEqual(pointer.move(point(1, 95)), { type: 'pan', dx: 35, dy: 0 });
  assert.equal(pointer.end(1).type, 'commit-camera');
});

test('two pointers take camera ownership and cancel an uncommitted leaf movement', () => {
  const pointer = createArbiter();
  pointer.start(point(1, 10), 'leaf');
  assert.equal(pointer.move(point(1, 30)).type, 'preview-object');
  assert.equal(pointer.start(point(2, 70)).type, 'rollback-object');
  const zoom = pointer.move(point(2, 85));
  assert.equal(zoom.type, 'pinch');
  assert.equal(zoom.scale, 55 / 40);
  assert.equal(pointer.end(1), undefined);
  assert.equal(pointer.move(point(2, 94)), undefined);
  assert.equal(pointer.end(2).type, 'commit-camera');

  pointer.start(point(1, 20), 'leaf');
  pointer.move(point(1, 50));
  assert.equal(pointer.cancel().type, 'cancel');
  assert.equal(pointer.end(1), undefined);
});

test('four physical tokens stay unique through carry, placement, takeback and replay', () => {
  let world = makeWorld();
  for (const item of tokens) world = changeWorld(world, { type: 'collect', id: item.id });
  assert.strictEqual(changeWorld(world, { type: 'collect', id: tokens[0].id }), world);
  world = changeWorld(world, { type: 'place-token', id: tokens[1].id, slot: 'leaf-a' });
  assert.equal(nestReady(world), false);
  assert.equal(tokenAvailable(world, tokens[1].id), false);
  world = changeWorld(world, { type: 'take-token', slot: 'leaf-a' });
  assert.ok(world.inventory.includes(tokens[1].id));
  for (const [index, slot] of slots.entries()) {
    const id = tokens[[0, 2, 1, 3][index]].id;
    world = changeWorld(world, { type: 'place-token', id, slot });
  }
  assert.equal(nestReady(world), true);
  assert.equal(world.inventory.length, 0);
  const next = changeWorld(world, { type: 'new-nest' });
  assert.equal(next.bird.instance, 2);
  assert.equal(nestReady(next), false);
  assert.ok(tokens.every(({ id }) => tokenAvailable(next, id)));
});

test('circuit and water use deterministic local state and preserve independent activity drafts', () => {
  let world = changeWorld(makeWorld(), { type: 'move-leaf', point: { x: 9900, y: -20 } });
  assert.deepEqual(world.leaf, { x: leafBounds.right, y: leafBounds.top });
  for (const index of [0, 1, 2]) world = changeWorld(world, { type: 'circuit-piece', index });
  assert.equal(lampLit(world), false);
  world = changeWorld(world, { type: 'circuit-switch' });
  assert.equal(lampLit(world), true);
  const pond = (action) => { world = changeWorld(world, { type: 'pond', action }); };
  pond({ type: 'condition', name: 'distance', value: 'far' });
  pond({ type: 'predict', value: 'miss' });
  assert.equal(world.pond.trials.length, 0);
  pond({ type: 'run' });
  assert.equal(world.pond.trials[0].outcome, 'reach');
  pond({ type: 'condition', name: 'spread', value: 'short' });
  const controlled = world;
  pond({ type: 'condition', name: 'distance', value: 'near' });
  assert.strictEqual(world, controlled);
  pond({ type: 'run' });
  assert.deepEqual(world.pond.trials.map((trial) => trial.outcome), ['reach', 'miss']);
  assert.equal(lampLit(world), true);
});

test('versioned saves round-trip, protect future versions and reject a duplicated token', () => {
  const save = freshSave();
  const token = tokens[0].id;
  save.world = changeWorld(save.world, { type: 'collect', id: token });
  save.world = changeWorld(save.world, { type: 'place-token', id: token, slot: 'leaf-a' });
  assert.deepEqual(decodeSave(JSON.stringify(save)), { status: 'ok', save });
  assert.equal(decodeSave('{broken').status, 'invalid');
  assert.equal(decodeSave(JSON.stringify({ ...save, version: 2 })).status, 'version');
  save.world.inventory.push(token);
  assert.equal(decodeSave(JSON.stringify(save)).status, 'invalid');
  const denied = () => { throw new Error('storage disabled'); };
  assert.equal(readSave({ getItem: denied }).status, 'unavailable');
  assert.equal(writeSave({ setItem: denied }, save), false);
});
