import { test } from 'node:test';
import assert from 'node:assert/strict';
import {
  changeActivity, initialActivities, rippleSource, rowFor, rowHasRoom, sortObjects, starters, starterUnits,
} from '../src/activities/model.js';
import { projectFrame } from '../src/presentation.js';
import { contactAge } from '../src/ripples.js';
import { createRecorder, initialState, leafStart, transition, world } from '../src/state.js';

test('starter rows extend their visible units and distinguish more than AB', () => {
  for (const [id, row] of Object.entries(starters)) {
    const unit = starterUnits[id];
    assert.ok(row.every((kind, index) => kind === unit[index % unit.length]));
  }
  assert.equal(starterUnits.abb[starters.abb.length % 3], starters.abb.at(-1));
  assert.equal(starterUnits.aab[starters.aab.length % 3], starters.aab.at(-1));
  assert.equal(starterUnits.abc[starters.abc.length % 3], 'stone');
});

test('extend and create accept arbitrary arrangements and support undo, reset and bounded rows', () => {
  let state = changeActivity(initialActivities(), { type: 'starter', key: 'abb' });
  state = changeActivity(state, { type: 'add', kind: 'stone', mode: 'extend' });
  state = changeActivity(state, { type: 'add', kind: 'lily_pad', mode: 'create' });
  assert.deepEqual(rowFor(state, 'extend'), [...starters.abb, 'stone']);
  assert.deepEqual(rowFor(state, 'create'), ['lily_pad']);
  const undone = changeActivity(state, { type: 'undo', mode: 'extend' });
  assert.deepEqual(rowFor(undone, 'extend'), starters.abb);
  assert.deepEqual(rowFor(undone, 'create'), ['lily_pad']);
  for (let i = 0; i < 20; i++) state = changeActivity(state, { type: 'add', kind: 'frog', mode: 'create' });
  assert.equal(rowFor(state, 'create').length, 10);
  assert.equal(rowHasRoom(state, 'create'), false);
  assert.deepEqual(rowFor(changeActivity(state, { type: 'clear-row', mode: 'create' }), 'create'), []);
  assert.deepEqual(rowFor(changeActivity(state, { type: 'starter', key: 'abc' }), 'extend'), starters.abc);
});

test('sorting accepts a grouping by shape, size or any other choice, with stable object IDs', () => {
  assert.equal(new Set(sortObjects.map(({ id }) => id)).size, 6);
  let state = initialActivities();
  for (const id of ['frog-small', 'stone-small']) {
    state = changeActivity(state, { type: 'select', id });
    state = changeActivity(state, { type: 'place', basket: 'middle' });
  }
  assert.deepEqual(state.locations, { 'frog-small': 'middle', 'stone-small': 'middle' });
  state = changeActivity(state, { type: 'select', id: 'frog-small' });
  state = changeActivity(state, { type: 'place', basket: 'tray' });
  assert.equal(state.locations['frog-small'], 'tray');
  assert.equal(state.locations['stone-small'], 'middle');
  assert.deepEqual(changeActivity(state, { type: 'clear-sort' }).locations, {});
});

test('near ripple reaches the leaf sooner than far, and the outside ripple never contacts it', () => {
  const source = (distance) => rippleSource(leafStart, world.width, distance);
  assert.ok(contactAge(source('near'), leafStart) < contactAge(source('far'), leafStart));
  assert.equal(contactAge(source('outside'), leafStart), Infinity);
  const build = (distance, reduced = false) => transition(initialState(reduced),
    { type: 'preview-ripple', ...source(distance) }, 0).state;
  const near = build('near');
  const far = build('far');
  assert.ok(projectFrame(near, 140).frame.leaf.y < leafStart.y);
  assert.equal(projectFrame(far, 140).frame.leaf.y, leafStart.y);
  assert.ok(projectFrame(far, 620).frame.leaf.y < leafStart.y);
  assert.equal(projectFrame(build('outside'), 620).frame.leaf.y, leafStart.y);
  assert.deepEqual(near.leaf, leafStart);
  const still = projectFrame(build('far', true), 110);
  assert.equal(still.frame.leaf.y, leafStart.y);
  assert.ok(still.frame['leaf-contact']);
  assert.equal(projectFrame(build('outside', true), 110).frame['leaf-contact'], undefined);
  assert.equal(projectFrame(far, 1100).animating, false);
});

test('comparison creates local feedback but leaves the v1 export untouched', () => {
  const recorder = createRecorder('synthetic-activity-check');
  const demo = transition(initialState(), { type: 'preview-ripple', x: 344, y: 406 }, 0);
  assert.equal(demo.observation, undefined);
  assert.equal(demo.state.ripples.length, 1);
  const direct = transition(demo.state, { type: 'tap-water', x: 344, y: 406 }, 1);
  recorder.append(direct.observation);
  assert.deepEqual(recorder.export(), {
    schema_version: 1, dropped_count: 0,
    observations: [{
      schema_version: 1, event_id: 'synthetic-activity-check:1', session_id: 'synthetic-activity-check', sequence: 1,
      experience_id: 'living-world.pond', experience_version: '0.1.0', action: 'tap', object_id: 'water',
      payload: { x: 344, y: 406 }, assistance: 'unknown',
    }],
  });
});
