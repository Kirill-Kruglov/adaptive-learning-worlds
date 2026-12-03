import { bounds } from './camera.js';
import { initialTrail } from './inventory.js';
import { initialCircuit } from './workshop.js';
import { distances } from './water/activities/model.js';
import { initialResearch, outcomeFor } from './water/activities/research.js';
import { rippleSpreads } from './water/ripples.js';

export const saveKey = 'living-pond.world.v1';
const trailPhases = ['source', 'carried', 'placed'];
const predictions = [null, 'reach', 'miss'];
const initial = () => ({
  version: 1,
  worldId: 'living-pond',
  camera: null,
  trail: initialTrail(),
  trailRun: 1,
  circuit: initialCircuit(),
  research: initialResearch(),
  settings: { motion: null, sound: false, labelControls: false },
});

function validConditions(setup) {
  return Object.hasOwn(distances, setup?.distance) && Object.hasOwn(rippleSpreads, setup?.spread);
}

function readResearch(value) {
  if (!validConditions(value?.conditions) || !predictions.includes(value.prediction) ||
      !Array.isArray(value.trials) || value.trials.length > 2 || typeof value.showing !== 'boolean') return initialResearch();
  if (!value.trials.every((trial) => validConditions(trial?.conditions) &&
    predictions.includes(trial.prediction) && trial.outcome === outcomeFor(trial.conditions))) return initialResearch();
  return { conditions: value.conditions, prediction: value.prediction, trials: value.trials,
    showing: value.trials.length > 0 && value.showing };
}

export function decodeSave(raw) {
  const state = initial();
  if (raw === null) return state;
  const value = JSON.parse(raw);
  if (value?.version !== 1 || value.worldId !== state.worldId) throw new Error('Unexpected world save version.');
  const camera = value.camera;
  if (camera && Number.isFinite(camera.x) && Number.isFinite(camera.y) && Number.isFinite(camera.zoom) &&
      camera.x >= 0 && camera.x <= bounds.width && camera.y >= 0 && camera.y <= bounds.height && camera.zoom > 0) {
    state.camera = { x: camera.x, y: camera.y, zoom: camera.zoom };
  }
  for (const item of Object.keys(state.trail)) {
    if (trailPhases.includes(value.trail?.[item])) state.trail[item] = value.trail[item];
  }
  if (Number.isSafeInteger(value.trailRun) && value.trailRun > 0) state.trailRun = value.trailRun;
  for (const part of Object.keys(state.circuit)) state.circuit[part] = value.circuit?.[part] === true;
  state.research = readResearch(value.research);
  state.settings = { motion: typeof value.settings?.motion === 'boolean' ? value.settings.motion : null,
    sound: value.settings?.sound === true, labelControls: value.settings?.labelControls === true };
  return state;
}

export function restore() {
  try {
    const raw = localStorage.getItem(saveKey);
    try {
      return { state: decodeSave(raw), writable: true };
    } catch {
      return { state: initial(), writable: false, notice: 'The saved world could not be read. This play session stays temporary.' };
    }
  } catch {
    return { state: initial(), writable: false, notice: 'Local storage is unavailable. This play session stays temporary.' };
  }
}

export function writeSave(state) {
  localStorage.setItem(saveKey, JSON.stringify(state));
}
