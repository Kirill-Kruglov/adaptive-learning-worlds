// Run against an owner-authorized, disposable v1 worker using synthetic media only.
import assert from 'node:assert/strict';
import { mkdtemp, realpath, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { basename, dirname, join } from 'node:path';
import { setTimeout } from 'node:timers/promises';
import { createStudioServer } from '../server.mjs';
import { mockPng } from '../src/mock-media.mjs';
import { UbuntuWorker } from '../src/ubuntu-worker.mjs';
import { packageSchema } from '../src/worker.mjs';
import { readZip } from '../src/zip.mjs';

const base = await realpath(tmpdir());
const workspace = await mkdtemp(join(base, 'studio-worker-smoke-'));
const workerUrl = process.argv[2] ?? 'http://127.0.0.1:8250';
let app;
try {
  const open = () => createStudioServer({ workspace, port: 0, worker: new UbuntuWorker(workerUrl, { interval: 120 }) });
  app = await open();
  async function request(path, data, status = 200) {
    const response = await fetch(app.url + '/api' + path, data === undefined ? undefined : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(data),
    });
    const value = await response.json();
    assert.equal(response.status, status, JSON.stringify(value));
    return value;
  }
  const caps = await request('/capabilities');
  for (const id of ['pillow-art', 'procedural-foley']) assert.ok(caps.backends.some((backend) => backend.id === id && backend.available), caps.note);
  const project = await request('/projects', { name: 'Synthetic v1 worker verification' }, 201);
  const path = '/projects/' + project.project_id;
  async function run(brief) {
    const queued = await request(path + '/jobs', brief, 202);
    for (let count = 0; count < 120; count++) {
      const result = await request(path + '/jobs/' + queued.job_id);
      if (result.status === 'succeeded') return result.output_revision_ids[0];
      assert.ok(['queued', 'running'].includes(result.status), JSON.stringify(result.error));
      await setTimeout(125);
    }
    assert.fail('Worker did not finish the synthetic smoke job.');
  }
  const reference = await request(path + '/references', { filename: 'synthetic-shapes.png', media_type: 'image/png',
    data_base64: mockPng(44).toString('base64'), license: 'Original synthetic fixture', source: 'Asset Studio mock renderer' }, 201);
  const firstProfile = await request(path + '/profiles', { type: 'style', name: 'Quiet ember study', description: 'A muted teal accent.' }, 201);
  const profile = await request(path + '/profiles', { type: 'style', name: 'Quiet ember study', description: 'A warm lilac accent.',
    previous_version_id: firstProfile.profile_version_id }, 201);
  const brief = { title: 'Synthetic lantern', prompt: 'Keep the silhouette.', backend_id: 'pillow-art', operation: 'image-edit',
    references: [{ role: 'image', reference_id: reference.reference_id }], profile_version_ids: [profile.profile_version_id], parameters: { color: '#5a4773' } };
  const initial = await run(brief);
  await app.close();
  app = await open();
  const correction = await run({ ...brief, prompt: 'Shift the accent to green.', parameters: { color: '#315e49' },
    parent_revision_id: initial, target_slot: 'primary' });
  const sound = await run({ title: 'Synthetic cue', prompt: 'A short damped chime.', backend_id: 'procedural-foley',
    operation: 'sound', parameters: { seconds: .25, seed: 17 } });
  for (const revisionId of [correction, sound]) await request(path + '/revisions/' + revisionId + '/review',
    { decision: 'approved', notes: 'Synthetic worker package check' }, 201);
  const { manifest, export_id } = await request(path + '/exports', { revision_ids: [correction, sound] }, 201);
  assert.equal(manifest.schema, packageSchema);
  assert.deepEqual(manifest.entries.map((item) => item.media_type).sort(), ['audio/ogg', 'image/webp']);
  const download = await fetch(app.url + '/api' + path + '/exports/' + export_id);
  assert.equal(download.status, 200);
  assert.equal(readZip(Buffer.from(await download.arrayBuffer()), 4 * 1024 * 1024).size, 3);
  console.log('Worker smoke passed: PNG reference, pinned style across restart, WebP correction, Ogg sound, approval and verified runtime ZIP.');
} finally {
  await app?.close();
  const target = await realpath(workspace);
  if (dirname(target) === base && basename(target).startsWith('studio-worker-smoke-')) await rm(target, { recursive: true });
}
