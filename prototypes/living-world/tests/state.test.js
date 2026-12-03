import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createRecorder, initialState, leafBounds, leafStart, maxRipples, scenePoint, transition } from '../src/state.js';
import { layers, projectFrame } from '../src/presentation.js';
import { waterModelPrompt } from '../src/narration.js';

const start = { type: 'begin-drag', id: 7, ...leafStart };
const apply = (state, action, now = 0) => transition(state, action, now).state;

test('drag preserves the grab offset, ignores a second pointer and clamps to water bounds', () => {
  let state = apply(initialState(), { ...start, x: start.x + 8, y: start.y + 5 });
  const unrelated = apply(state, { ...start, id: 8 });
  assert.strictEqual(unrelated, state);
  state = apply(state, { type: 'move-drag', id: 7, x: 400, y: 440 });
  assert.deepEqual(state.leaf, { x: 392, y: 435 });
  state = apply(state, { type: 'move-drag', id: 7, x: 1100, y: 700 });
  assert.deepEqual(state.leaf, { x: leafBounds.right, y: leafBounds.bottom });
  const result = transition(state, { type: 'end-drag', id: 7 }, 2);
  assert.equal(result.state.drag, null);
  assert.deepEqual(result.observation.payload, { from: leafStart, to: result.state.leaf });
  assert.equal(transition(result.state, { type: 'end-drag', id: 7 }, 3).observation, undefined);
});

test('cancel rolls back, a tap never records a move, and keyboard nudge is bounded', () => {
  let state = apply(initialState(), start);
  assert.equal(transition(state, { type: 'end-drag', id: 7 }, 0).observation, undefined);
  state = apply(state, { type: 'move-drag', id: 7, x: 880, y: 700 });
  const cancelled = transition(state, { type: 'cancel-drag', id: 7 }, 2);
  assert.deepEqual(cancelled.state.leaf, leafStart);
  assert.equal(cancelled.observation, undefined);
  assert.equal(apply(cancelled.state, { type: 'nudge-leaf', dx: -999, dy: -999 }).leaf.y, leafBounds.top);
});

test('coordinate mapping is independent of viewport size and water taps are bounded', () => {
  assert.deepEqual(scenePoint(250, 145, { left: 10, top: 10, width: 480, height: 270 }), { x: 480, y: 270 });
  const { observation } = transition(initialState(), { type: 'tap-water', x: -10, y: 0 }, 0);
  assert.deepEqual(observation.payload, { x: 0, y: 269 });
});

test('light and sound are independent; reduced motion has static feedback and expires', () => {
  let state = apply(initialState(true), { type: 'toggle-light' });
  assert.equal(state.muted, true);
  state = apply(state, { type: 'toggle-sound' });
  assert.equal(state.night, true);
  assert.equal(state.muted, false);
  state = apply(state, { type: 'tap-frog' }, 50);
  const a = projectFrame(state, 90).frame;
  const b = projectFrame(state, 150).frame;
  assert.deepEqual(a.frog, b.frog);
  assert.deepEqual(a['ring-0'], b['ring-0']);
  assert.ok(a['frog-glow']);
  assert.equal(projectFrame(state, 1000).animating, false);
  for (let i = 0; i < 10; i++) state = apply(state, { type: 'tap-frog' }, i * 50);
  assert.equal(state.ripples.length, maxRipples);
  assert.equal(layers.filter((layer) => layer.startsWith('ring-')).length, maxRipples);
});

test('the water model prompt describes the ripple shown in each motion mode', () => {
  for (const reduced of [true, false]) {
    const state = apply(initialState(reduced), { type: 'tap-water', x: 650, y: 430 });
    const start = projectFrame(state, 100).frame['ring-0'].scale;
    const later = projectFrame(state, 200).frame['ring-0'].scale;
    const prompt = waterModelPrompt(reduced);
    if (reduced) {
      assert.equal(start, later);
      assert.match(prompt, /a still ring marks/i);
      assert.doesNotMatch(prompt, /watch the rings spread/i);
    } else {
      assert.ok(later > start);
      assert.match(prompt, /watch the rings spread/i);
    }
  }
});

test('non-pointer water activation still projects a ring without exporting a location', () => {
  const { state, observation } = transition(initialState(), { type: 'tap-water', input: 'non_pointer' }, 0);
  const projection = projectFrame(state, 100);
  assert.deepEqual(observation.payload, { input: 'non_pointer' });
  assert.equal(projection.animating, true);
  assert.equal(projection.frame['ring-0'].x, 480);
});

test('deterministic fixture records actions with a version and unknown assistance', async () => {
  const recorder = createRecorder('synthetic-pond-demo');
  let state = initialState();
  for (const action of [
    { type: 'tap-frog' }, { type: 'tap-water', x: 701, y: 440 },
    { type: 'nudge-leaf', dx: 32, dy: 0 }, { type: 'toggle-light' },
  ]) {
    const result = transition(state, action, 0);
    state = result.state;
    recorder.append(result.observation);
  }
  const expected = JSON.parse(await readFile(new URL('./fixtures/pond-observations.json', import.meta.url), 'utf8'));
  assert.deepEqual(recorder.export(), expected);
  const copy = recorder.export();
  copy.observations[1].payload.x = 123;
  assert.deepEqual(recorder.export(), expected);
});

test('the in-memory cap keeps the latest observations and preserves sequence values', () => {
  const recorder = createRecorder('local-test', 2);
  const item = transition(initialState(), { type: 'tap-frog' }, 0).observation;
  recorder.append(item);
  recorder.append(item);
  recorder.append(item);
  const result = recorder.export();
  assert.equal(result.dropped_count, 1);
  assert.deepEqual(result.observations.map((event) => event.sequence), [2, 3]);
});
