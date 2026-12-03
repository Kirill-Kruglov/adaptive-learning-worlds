import { test } from 'node:test';
import assert from 'node:assert/strict';
import { changeLifeCycle, followingStage, frogStages, initialLifeCycle } from '../src/activities/life-cycle.js';
import { changeResearch, initialResearch, outcomeFor } from '../src/activities/research.js';
import { changeRoute, initialRoute, testRoute } from '../src/activities/routes.js';
import { rippleSource } from '../src/activities/model.js';
import { projectFrame } from '../src/presentation.js';
import { contactAge, rippleScale } from '../src/ripples.js';
import { initialState, leafStart, transition, world } from '../src/state.js';
import { selectPreviewPort } from '../scripts/lan-host.mjs';

test('the life model is ordinal, preserves an explicitly chosen prediction and never loops an adult into eggs', () => {
  assert.deepEqual(frogStages, ['frog_eggs', 'tadpole', 'froglet', 'adult_frog']);
  assert.equal(followingStage('tadpole'), 'froglet');
  assert.equal(followingStage('adult_frog'), undefined);
  assert.equal(followingStage('unknown'), undefined);
  let state = initialLifeCycle();
  state = changeLifeCycle(state, { type: 'predict', value: 'adult_frog' });
  assert.equal(state.revealed, false);
  state = changeLifeCycle(state, { type: 'reveal' });
  assert.equal(state.prediction, 'adult_frog');
  assert.strictEqual(changeLifeCycle(state, { type: 'predict', value: 'tadpole' }), state);
  state = changeLifeCycle(state, { type: 'stage', value: 'tadpole' });
  assert.equal(state.prediction, undefined);
  assert.equal(state.revealed, false);
  state = changeLifeCycle(state, { type: 'stage', value: 'adult_frog' });
  assert.strictEqual(changeLifeCycle(state, { type: 'reveal' }), state);
});

test('compare and sequence operations accept choices without grading and keep separate drafts', () => {
  let state = changeLifeCycle(initialLifeCycle(), { type: 'compare-second', value: 'adult_frog' });
  state = changeLifeCycle(state, { type: 'sequence-add', value: 'froglet' });
  state = changeLifeCycle(state, { type: 'sequence-add', value: 'frog_eggs' });
  state = changeLifeCycle(state, { type: 'sequence-reference' });
  assert.deepEqual(state.compare, ['frog_eggs', 'adult_frog']);
  assert.deepEqual(state.sequence, ['froglet', 'frog_eggs']);
  assert.equal(state.showOrder, true);
  assert.deepEqual(changeLifeCycle(state, { type: 'sequence-undo' }).sequence, ['froglet']);
  assert.equal(state.stage, 'frog_eggs');
});

const pieces = (...cells) => cells.map((cell) => ({ cell, kind: 'stone' }));

test('two routes get around the reeds and a hop cannot jump through a reed cell', () => {
  const upper = testRoute(pieces(0, 2, 4), 2);
  const lower = testRoute(pieces(15, 17, 19), 2);
  assert.equal(upper.stop, null);
  assert.equal(lower.stop, null);
  assert.deepEqual(upper.visited.map(({ direction }) => direction), ['up', 'right', 'right', 'down']);
  assert.deepEqual(lower.visited.map(({ direction }) => direction), ['down', 'right', 'right', 'up']);
  assert.equal(testRoute(pieces(6, 8, 9), 2).stop, 'reeds');
  assert.equal(testRoute(pieces(0, 2, 4), 1).stop, 'distance');
  assert.equal(testRoute(pieces(1, 2, 4), 2).stop, 'turn');
});

test('route drafts allow surface changes, keep their order and can be cleared', () => {
  let state = initialRoute();
  state = changeRoute(state, { type: 'place', value: 0 });
  state = changeRoute(state, { type: 'surface', value: 'stone' });
  state = changeRoute(state, { type: 'place', value: 2 });
  assert.deepEqual(state.row, [{ cell: 0, kind: 'lily_pad' }, { cell: 2, kind: 'stone' }]);
  assert.strictEqual(changeRoute(state, { type: 'place', value: 7 }), state);
  assert.strictEqual(changeRoute(state, { type: 'place', value: 0 }), state);
  state = changeRoute(state, { type: 'test' });
  assert.ok(state.result);
  assert.equal(changeRoute(state, { type: 'undo' }).result, null);
  assert.deepEqual(changeRoute(state, { type: 'clear' }).row, []);
});

const choose = (state, name, value) => changeResearch(state, { type: 'condition', name, value });
const experiment = (state) => changeResearch(state, { type: 'run' });

test('water experiments separate prediction from outcome and retain a controlled pair, including repeats', () => {
  let state = choose(initialResearch(), 'distance', 'far');
  state = changeResearch(state, { type: 'predict', value: 'miss' });
  assert.deepEqual(state.trials, []);
  state = experiment(state);
  assert.deepEqual(state.trials[0], { conditions: { distance: 'far', spread: 'wide' }, prediction: 'miss', outcome: 'reach' });
  assert.strictEqual(experiment(state), state);

  state = choose(state, 'spread', 'short');
  assert.strictEqual(choose(state, 'distance', 'near'), state);
  assert.equal(state.prediction, null);
  state = experiment(state);
  assert.deepEqual(state.trials.map(({ outcome }) => outcome), ['reach', 'miss']);
  const repeated = experiment(changeResearch(state, { type: 'repeat' }));
  assert.deepEqual(repeated.trials.map(({ outcome }) => outcome), ['miss', 'miss']);
  assert.deepEqual(repeated.trials[0].conditions, repeated.trials[1].conditions);
});

test('experiment reach agrees with the shared ripple projection without emitting an observation', () => {
  for (const spread of ['short', 'wide']) {
    for (const distance of ['near', 'far', 'outside']) {
      const result = transition(initialState(true),
        { type: 'preview-ripple', ...rippleSource(leafStart, world.width, distance), spread }, 0);
      assert.equal(result.observation, undefined);
      const projected = projectFrame(result.state, 100).frame;
      assert.equal(Boolean(projected['leaf-contact']), outcomeFor({ spread, distance }) === 'reach');
      assert.equal(projected.leaf.y, leafStart.y);
    }
  }
});

test('varying spread keeps the expansion rate fixed until the shorter front stops', () => {
  const near = { x: 32, y: 0 };
  const far = { x: 86, y: 0 };
  const origin = { x: 0, y: 0 };
  assert.equal(contactAge(near, origin, 'short'), contactAge(near, origin, 'wide'));
  assert.equal(rippleScale(200, 'short'), rippleScale(200, 'wide'));
  assert.equal(contactAge(far, origin, 'short'), Infinity);
  assert.ok(Number.isFinite(contactAge(far, origin, 'wide')));
});

test('a separate LAN preview port preserves the existing default and rejects invalid binds', () => {
  assert.equal(selectPreviewPort(undefined), 4173);
  assert.equal(selectPreviewPort('4190'), 4190);
  for (const port of ['0', '', '65536', '4190.5', '0x105E', 'http://localhost:4190']) {
    assert.throws(() => selectPreviewPort(port), /POND_PREVIEW_PORT/);
  }
});
