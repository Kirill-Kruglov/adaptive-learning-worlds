import { startingCamera } from './camera.js';
import { boundLeaf, map, tokenById } from './map.js';
import { makeWorld, slots } from './world.js';
import { distances, pondOutcome, spreads } from './activities/pond.js';

export const saveKey = 'alw.willow-pond.save';
export const saveVersion = 1;
export const defaults = Object.freeze({ cameraButtons: true, returnGesture: true, motion: 'system' });

export const freshSave = () => ({
  version: saveVersion, world: makeWorld(), camera: { ...startingCamera }, settings: { ...defaults },
});

const object = (value) => value !== null && typeof value === 'object' && !Array.isArray(value);
const point = (value) => object(value) && Number.isFinite(value.x) && Number.isFinite(value.y);
const prediction = (value) => ['reach', 'miss', null].includes(value);
const condition = (value) => object(value) && Object.hasOwn(distances, value.distance) && Object.hasOwn(spreads, value.spread);
const difference = (a, b) => Number(a.distance !== b.distance) + Number(a.spread !== b.spread);

function readPond(value) {
  if (!object(value) || !condition(value.conditions) || !prediction(value.prediction) || !Array.isArray(value.trials)
    || value.trials.length > 2 || typeof value.showing !== 'boolean') throw new Error('invalid pond state');
  const trials = value.trials.map((trial) => {
    if (!object(trial) || !condition(trial.conditions) || !prediction(trial.prediction)
      || trial.outcome !== pondOutcome(trial.conditions)) throw new Error('invalid pond trial');
    return { conditions: cleanCondition(trial.conditions), prediction: trial.prediction, outcome: trial.outcome };
  });
  const last = trials.at(-1);
  if ((trials.length === 2 && difference(trials[0].conditions, trials[1].conditions) > 1)
    || (last && difference(value.conditions, last.conditions) > 1)
    || (value.showing && (!last || difference(value.conditions, last.conditions) || value.prediction !== null))) {
    throw new Error('invalid pond comparison');
  }
  return { conditions: cleanCondition(value.conditions), prediction: value.prediction, trials, showing: value.showing };
}

function cleanCondition(value) {
  return { distance: value.distance, spread: value.spread };
}

export function decodeSave(raw) {
  if (raw == null) return { status: 'empty', save: freshSave() };
  try {
    const data = JSON.parse(raw);
    if (!object(data)) throw new Error('invalid save');
    if (data.version !== saveVersion) return { status: 'version', save: freshSave() };
    const { world, camera, settings } = data;
    if (!object(world) || !object(world.bird) || !object(world.bird.placements) || !Array.isArray(world.inventory)
      || !Number.isSafeInteger(world.bird.instance) || world.bird.instance < 1 || !point(world.leaf)) throw new Error('invalid world');
    const carried = [...world.inventory, ...Object.values(world.bird.placements)];
    if (carried.some((id) => !tokenById.has(id)) || new Set(carried).size !== carried.length
      || Object.keys(world.bird.placements).some((key) => !slots.includes(key))) throw new Error('invalid tokens');
    if (!object(world.circuit) || !Array.isArray(world.circuit.pieces) || world.circuit.pieces.length !== 3
      || world.circuit.pieces.some((piece) => ![null, 'link', 'gap'].includes(piece))
      || typeof world.circuit.switchOn !== 'boolean') throw new Error('invalid circuit');
    if (!point(camera) || !Number.isFinite(camera.zoom) || camera.zoom < 0.46 || camera.zoom > 1.65
      || camera.x < 0 || camera.x > map.width || camera.y < 0 || camera.y > map.height) throw new Error('invalid camera');
    if (!object(settings) || typeof settings.cameraButtons !== 'boolean' || typeof settings.returnGesture !== 'boolean'
      || !['system', 'reduced', 'full'].includes(settings.motion)) throw new Error('invalid settings');
    return { status: 'ok', save: {
      version: saveVersion,
      world: {
        inventory: world.inventory.slice(), leaf: boundLeaf(world.leaf),
        bird: { instance: world.bird.instance, placements: { ...world.bird.placements } },
        circuit: { pieces: world.circuit.pieces.slice(), switchOn: world.circuit.switchOn },
        pond: readPond(world.pond),
      },
      camera: { x: camera.x, y: camera.y, zoom: camera.zoom },
      settings: { cameraButtons: settings.cameraButtons, returnGesture: settings.returnGesture, motion: settings.motion },
    } };
  } catch {
    return { status: 'invalid', save: freshSave() };
  }
}

export function readSave(storage) {
  try { return decodeSave(storage.getItem(saveKey)); }
  catch { return { status: 'unavailable', save: freshSave() }; }
}

export function writeSave(storage, state) {
  try {
    storage.setItem(saveKey, JSON.stringify(state));
    return true;
  } catch { return false; }
}
