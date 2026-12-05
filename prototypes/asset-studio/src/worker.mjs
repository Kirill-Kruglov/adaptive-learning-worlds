import { setTimeout } from 'node:timers/promises';
import { mockOutput } from './mock-media.mjs';

export const apiSchema = 'alw.asset-studio.api.v1';
export const revisionSchema = 'alw.asset-studio.revision.v1';
export const packageSchema = 'alw.asset-studio.package.v1';
export const authoringPackageSchema = 'alw.asset-studio.authoring-package.v1';

const role = (id, label, media_kinds) => ({ id, label, media_kinds, access_classes: ['general'] });
const style = role('style', 'Style reference', ['image']);
const layout = role('composition', 'Layout reference', ['image']);
const sound = role('audio_guide', 'Sound reference', ['audio']);
const motion = role('motion', 'Motion reference', ['animation', 'video']);
const operations = [
  { id: 'image', label: 'Still image', media_type: 'image/png', reference_roles: [style, layout], supports_revision: true },
  { id: 'animation', label: 'Animation', media_type: 'image/gif', reference_roles: [style, motion], supports_revision: true },
  { id: 'audio', label: 'Sound', media_type: 'audio/wav', reference_roles: [sound], supports_revision: true },
];

export class MockWorker {
  mode = 'mock';
  async capabilities() {
    return {
      schema: apiSchema,
      mode: this.mode,
      note: 'Mock output is a deterministic sample. References affect the sample seed; their visual or audio content is not interpreted.',
      backends: [
        { id: 'mock', label: 'Mock worker', available: true, operations },
        { id: 'mock-unsupported', label: 'Requires a real worker', available: false, operations: [
          { id: 'video', label: 'Video generation', media_type: 'video/webm', reference_roles: [motion] },
          { id: 'speech', label: 'Speech synthesis', media_type: 'audio/wav', reference_roles: [] },
        ] },
      ],
    };
  }

  async generate({ request, references, signal, progress }) {
    const start = performance.now();
    for (const [fraction, phase] of [[.15, 'Preparing the sample'], [.43, 'Arranging media'], [.72, 'Rendering media'], [.89, 'Checking the files']]) {
      await setTimeout(300, undefined, { signal });
      await progress(fraction, phase);
    }
    if (request.parameters.simulate_failure) {
      throw Object.assign(new Error('The mock worker was asked to demonstrate an error.'), { code: 'MOCK_TEST_ERROR' });
    }
    const slots = request.target_slot ? [request.target_slot] : request.operation === 'image' ? ['primary', 'detail'] : ['primary'];
    const files = mockOutput(request.operation, request, references.map(({ sha256 }) => sha256), slots);
    return {
      files,
      license: 'Original synthetic mock sample. Owner review use.',
      provenance: {
        source: 'mock', backend_id: 'mock', model: 'deterministic-placeholder-v1',
        parameters: { ...request.parameters, seed: files[0].seed }, elapsed_ms: Math.round(performance.now() - start),
        resource_use: null,
      },
    };
  }
}
