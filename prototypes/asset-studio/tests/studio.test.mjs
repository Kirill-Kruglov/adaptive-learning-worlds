import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createServer, get } from 'node:http';
import { mkdtemp, realpath, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, basename } from 'node:path';
import { setTimeout } from 'node:timers/promises';
import { inflateRawSync } from 'node:zlib';
import { createStudioServer } from '../server.mjs';
import { mockGif, mockPng, mockWav } from '../src/mock-media.mjs';
import { digest } from '../src/storage.mjs';
import { UbuntuWorker, workerEndpoint } from '../src/ubuntu-worker.mjs';
import { apiSchema, authoringPackageSchema, packageSchema, revisionSchema } from '../src/worker.mjs';
import { createZip, readZip } from '../src/zip.mjs';
import { fixtureOgg } from './video-fixture.mjs';

async function sandbox(t) {
  const base = await realpath(tmpdir());
  const directory = await mkdtemp(join(base, 'asset-studio-test-'));
  t.after(async () => {
    const target = await realpath(directory);
    if (dirname(target) === base && basename(target).startsWith('asset-studio-test-')) await rm(target, { recursive: true });
  });
  return directory;
}

async function api(app, path, body, status = 200) {
  const response = await fetch(app.url + '/api' + path, body === undefined ? undefined : {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  });
  const output = await response.json();
  assert.equal(response.status, status, JSON.stringify(output));
  return output;
}

const mediaValue = (filename, media_type, bytes, options = {}) =>
  ({ filename, media_type, data_base64: bytes.toString('base64'), ...options });

async function waitFor(app, path, jobId) {
  for (let index = 0; index < 90; index++) {
    const job = await api(app, path + '/jobs/' + jobId);
    if (['failed', 'cancelled', 'succeeded'].includes(job.status)) return job;
    await setTimeout(55);
  }
  assert.fail('Job did not finish.');
}

async function submit(app, path, overrides = {}) {
  const job = await api(app, path + '/jobs', {
    title: 'Lamplight', prompt: 'Original lantern with a warm glow', backend_id: 'mock',
    operation: 'image', ...overrides,
  }, 202);
  return waitFor(app, path, job.job_id);
}

function zipContents(zip) {
  const files = {};
  let offset = 0;
  while (zip.readUInt32LE(offset) === 0x04034b50) {
    const packed = zip.readUInt32LE(offset + 18);
    const namelen = zip.readUInt16LE(offset + 26);
    const extra = zip.readUInt16LE(offset + 28);
    const name = zip.subarray(offset + 30, offset + 30 + namelen).toString();
    const start = offset + 30 + namelen + extra;
    files[name] = inflateRawSync(zip.subarray(start, start + packed));
    offset = start + packed;
  }
  return files;
}

test('mock workflow pins inputs, preserves the parent and exports reproducible approved revisions', async (t) => {
  const workspace = await sandbox(t);
  const app = await createStudioServer({ workspace, port: 0 });
  try {
    const project = await api(app, '/projects', { name: 'Night study' }, 201);
    const path = '/projects/' + project.project_id;
    const ref = await api(app, path + '/references', mediaValue('study.png', 'image/png', mockPng(8), { license: 'Synthetic owner test' }), 201);
    const style = await api(app, path + '/profiles', { type: 'style', name: 'Ink', description: 'Dark purple' }, 201);
    const newer = await api(app, path + '/profiles', { type: 'style', name: 'Ink', description: 'Warm amber', previous_version_id: style.profile_version_id }, 201);
    assert.equal(newer.number, 2);
    assert.equal(newer.profile_id, style.profile_id);
    const generated = await submit(app, path, { references: [{ reference_id: ref.reference_id, role: 'style' }],
      profile_version_ids: [style.profile_version_id] });
    assert.equal(generated.status, 'succeeded');
    const [initial] = (await api(app, path)).revisions;
    assert.deepEqual(initial.provenance.profile_version_ids, [style.profile_version_id]);
    assert.equal(initial.provenance.input_hashes[0].sha256, ref.sha256);
    const corrected = await submit(app, path, { prompt: 'Brighten the lantern edge', parent_revision_id: initial.revision_id, target_slot: 'primary' });
    assert.equal(corrected.status, 'succeeded');
    const [, child] = (await api(app, path)).revisions;
    assert.equal(child.parent_revision_id, initial.revision_id);
    assert.notEqual(child.files[0].sha256, initial.files[0].sha256);
    assert.equal(child.files[1].sha256, initial.files[1].sha256);
    const manual = await api(app, path + '/manual', { reference_id: ref.reference_id, parent_revision_id: child.revision_id, target_slot: 'detail' }, 201);
    assert.equal(manual.files[0].sha256, child.files[0].sha256);
    assert.equal(manual.files[1].license, 'Synthetic owner test');
    assert.equal(manual.license, 'See rights for each file.');
    await api(app, path + '/exports', { revision_ids: [manual.revision_id] }, 409);
    await api(app, path + '/revisions/' + manual.revision_id + '/review', { decision: 'approved', notes: 'Approved for local test' }, 201);
    const exported = await api(app, path + '/exports', { revision_ids: [manual.revision_id] }, 201);
    const second = await api(app, path + '/exports', { revision_ids: [manual.revision_id] }, 201);
    assert.equal(exported.sha256, second.sha256);
    const zip = Buffer.from(await (await fetch(app.url + '/api' + path + '/exports/' + exported.export_id)).arrayBuffer());
    assert.equal(digest(zip), exported.sha256);
    const files = zipContents(zip);
    assert.equal(digest(files['manifest.json']), exported.manifest_sha256);
    const manifest = JSON.parse(files['manifest.json']);
    assert.equal(manifest.schema, authoringPackageSchema);
    for (const file of manifest.revisions[0].files) assert.equal(digest(files[file.path]), file.sha256);
    await api(app, path + '/revisions/' + manual.revision_id + '/review', { decision: 'rejected' }, 201);
    await api(app, path + '/exports', { revision_ids: [manual.revision_id] }, 409);
  } finally { await app.close(); }
  const reopened = await createStudioServer({ workspace, port: 0 });
  try {
    const [project] = await api(reopened, '/projects');
    assert.equal((await api(reopened, '/projects/' + project.project_id)).revisions.length, 3);
  } finally { await reopened.close(); }
});

test('mock audio and animated results, cancellation, failure, and restricted references', async (t) => {
  const app = await createStudioServer({ workspace: await sandbox(t), port: 0 });
  try {
    const project = await api(app, '/projects', { name: 'Motion studies' }, 201);
    const path = '/projects/' + project.project_id;
    assert.match((await api(app, '/capabilities')).note, /deterministic sample/);
    await api(app, path + '/references', mediaValue('unsafe.svg', 'image/svg+xml', Buffer.from('<svg/>')), 400);
    const restricted = await api(app, path + '/references', mediaValue('consent.wav', 'audio/wav', mockWav(17), {
      access_class: 'restricted', consent_basis: 'Licensed synthetic fixture',
    }), 201);
    const privateRoute = '/api' + path + '/media/' + restricted.sha256;
    assert.equal((await fetch(app.url + privateRoute)).status, 404);
    await api(app, path + '/references', mediaValue('duplicate.wav', 'audio/wav', mockWav(17)), 409);
    await api(app, path + '/manual', { reference_id: restricted.reference_id }, 400);
    await api(app, path + '/jobs', { title: 'Invalid', prompt: 'Invalid reference', backend_id: 'mock',
      operation: 'audio', references: [{ reference_id: restricted.reference_id, role: 'audio_guide' }] }, 400);
    const queued = await api(app, path + '/jobs', { title: 'Stop', prompt: 'Cancel this', backend_id: 'mock', operation: 'image' }, 202);
    await api(app, path + '/jobs/' + queued.job_id + '/cancel', {});
    assert.equal((await waitFor(app, path, queued.job_id)).status, 'cancelled');
    const failed = await submit(app, path, { parameters: { simulate_failure: true } });
    assert.equal(failed.error.code, 'MOCK_TEST_ERROR');
    assert.equal((await submit(app, path, { operation: 'animation' })).status, 'succeeded');
    assert.equal((await submit(app, path, { operation: 'audio' })).status, 'succeeded');
    const [animation, audio] = (await api(app, path)).revisions;
    assert.equal(animation.files[0].media_type, 'image/gif');
    const range = await fetch(app.url + '/api' + path + '/media/' + audio.files[0].sha256, { headers: { Range: 'bytes=0-3' } });
    assert.equal(range.status, 206);
    assert.equal(await range.text(), 'RIFF');
    const badHost = await new Promise((accept, reject) => {
      get(app.url + '/api/projects', { headers: { Host: 'unrelated.invalid' } }, (response) => {
        response.resume();
        accept(response.statusCode);
      }).on('error', reject);
    });
    assert.equal(badHost, 403);
    assert.equal((await fetch(app.url + '/api/projects', { headers: { Origin: 'http://unrelated.invalid' } })).status, 403);
  } finally { await app.close(); }
});

test('loopback bridge follows the Ubuntu capability role map, pins a worker parent and verifies bytes and voice access', async (t) => {
  assert.throws(() => workerEndpoint('https://example.test/v1'), /loopback/);
  const files = [mockPng(9), mockPng(10), fixtureOgg, mockPng(13)];
  const remoteId = (number) => 'rev-' + String(number).padStart(32, '0');
  const runtimeHash = digest(fixtureOgg);
  const runtimePath = 'media/' + runtimeHash + '.ogg';
  const runtimeManifest = { schema: packageSchema, entries: [{ revision_id: remoteId(2), asset_id: 'fixture-narration',
    slot: 'primary', path: runtimePath, sha256: runtimeHash, media_type: 'audio/ogg', bytes: fixtureOgg.length,
    media: { duration: 0.1 }, rights: { license: 'Original fixture', source: 'Synthetic silence' }, review_id: remoteId(2) + '.000001' }] };
  const runtimeZip = createZip([{ name: 'manifest.json', bytes: Buffer.from(JSON.stringify(runtimeManifest)) }, { name: runtimePath, bytes: fixtureOgg }]);
  let corruptPackage = false;
  const observed = { imports: [], jobs: [], profiles: [], reviews: [] };
  const bridge = createServer(async (request, response) => {
    let body;
    if (request.method === 'POST') {
      const chunks = [];
      for await (const chunk of request) chunks.push(chunk);
      body = JSON.parse(Buffer.concat(chunks));
    }
    const json = (payload) => response.writeHead(200, { 'Content-Type': 'application/json' }).end(JSON.stringify(payload));
    const operation = (id, media_type, reference_roles) => ({ id, label: id, media_type, reference_roles, supports_revision: true });
    if (request.url === '/v1/capabilities') return json({ schema: apiSchema, backends: [{ id: 'fixture', label: 'Contract fixture', available: true, operations: [
      operation('image', 'image/png', { image: { media: ['image/png'], min: 1, max: 1, access_class: 'public' } }),
      operation('speech', 'audio/wav', { voice: { media: ['audio/wav'], min: 1, max: 1, access_class: 'restricted-voice' } }),
    ] }] });
    if (request.url === '/v1/imports') {
      observed.imports.push(body);
      return json({ reference_id: 'fixture-ref-' + observed.imports.length, media_type: body.media_type,
        sha256: digest(Buffer.from(body.data_base64, 'base64')), access_class: body.access_class });
    }
    if (request.url === '/v1/profiles') {
      observed.profiles.push(body);
      return json({ profile_version_id: [body.type, body.name, body.version].join('.') });
    }
    if (request.url === '/v1/jobs') {
      observed.jobs.push(body);
      return json({ job_id: String(observed.jobs.length - 1) });
    }
    if (request.url.startsWith('/v1/jobs/')) return json({ status: 'succeeded', output_revision_ids: [remoteId(request.url.split('/').at(-1))] });
    if (request.url.endsWith('/review')) {
      observed.reviews.push({ url: request.url, body });
      return json({ review_id: 'fixture-review' });
    }
    if (request.url === '/v1/exports') {
      assert.deepEqual(body, { revision_ids: [remoteId(2)] });
      return json({ export_id: 'fixture-package', sha256: digest(runtimeZip), manifest: runtimeManifest });
    }
    if (request.url === '/v1/exports/fixture-package/download') return response.end(corruptPackage ? Buffer.from('invalid') : runtimeZip);
    if (request.url.startsWith('/v1/revisions/')) {
      const revision_id = request.url.split('/').at(-1);
      const number = Number(revision_id.split('-').at(-1));
      const bytes = files[number];
      return json({ schema: revisionSchema, revision_id, license: 'Original fixture',
        provenance: { model: 'fixture', parameters: { transcript: 'private text', seed: 1 } },
        slots: { primary: { rights: { license: 'Original fixture', source: 'Synthetic fixture' } } },
        files: [{ slot: 'primary', filename: 'primary', media_type: number === 2 ? 'audio/ogg' : 'image/png',
          sha256: digest(bytes), byte_length: bytes.length }] });
    }
    const hash = request.url.split('/').at(-1);
    const file = files.find((bytes) => digest(bytes) === hash);
    if (!file) return response.writeHead(404).end();
    response.end(file === files[3] ? Buffer.alloc(file.length) : file);
  });
  await new Promise((accept) => bridge.listen(0, '127.0.0.1', accept));
  const worker = new UbuntuWorker('http://127.0.0.1:' + bridge.address().port, { interval: 5 });
  const app = await createStudioServer({ workspace: await sandbox(t), port: 0, worker });
  try {
    const project = await api(app, '/projects', { name: 'Worker adapter' }, 201);
    const path = '/projects/' + project.project_id;
    const input = await api(app, path + '/references', mediaValue('guide.png', 'image/png', mockPng(4)), 201);
    const payload = { backend_id: 'fixture', operation: 'image', references: [{ reference_id: input.reference_id, role: 'image' }] };
    assert.equal((await submit(app, path, payload)).status, 'succeeded');
    const first = (await api(app, path)).revisions[0];
    assert.equal((await submit(app, path, { ...payload, parent_revision_id: first.revision_id, target_slot: 'primary' })).status, 'succeeded');
    assert.equal(observed.jobs[1].parent_revision_id, remoteId(0));
    assert.equal(observed.jobs[0].target_slot, 'primary');
    assert.equal(observed.imports[0].access_class, 'public');
    await api(app, path + '/revisions/' + first.revision_id + '/review', { decision: 'approved' }, 201);
    assert.equal(observed.reviews[0].url, '/v1/revisions/' + remoteId(0) + '/review');
    assert.deepEqual(observed.reviews[0].body,
      { decision: 'approved', reviewer: 'Local Asset Studio reviewer', note: 'Reviewed in local Asset Studio.' });
    const restricted = await api(app, path + '/references', mediaValue('voice.wav', 'audio/wav', mockWav(9),
      { access_class: 'restricted', consent_basis: 'Synthetic licensed fixture' }), 201);
    const profile = await api(app, path + '/profiles', { type: 'voice', name: 'Synthetic voice', description: 'Fixture only',
      voice: { reference_id: restricted.reference_id, basis: 'licensed-synthetic-reference', authorization_id: 'rights-fixture',
        transcript: 'private text', allow_synthesis: true } }, 201);
    assert.equal(profile.voice.transcript, undefined);
    const speech = await submit(app, path, { backend_id: 'fixture', operation: 'speech',
      references: [{ reference_id: restricted.reference_id, role: 'voice' }], profile_version_ids: [profile.profile_version_id] });
    assert.equal(speech.status, 'succeeded');
    assert.equal(observed.imports[1].access_class, 'restricted-voice');
    assert.equal(observed.profiles[0].settings.basis, 'licensed-synthetic-reference');
    assert.equal(observed.profiles[0].name, profile.profile_id);
    const speechId = speech.output_revision_ids[0];
    await api(app, path + '/revisions/' + speechId + '/review', { decision: 'approved' }, 201);
    const packageResult = await api(app, path + '/exports', { revision_ids: [speechId] }, 201);
    assert.equal(packageResult.kind, 'runtime');
    assert.deepEqual(packageResult.manifest, runtimeManifest);
    const downloaded = Buffer.from(await (await fetch(app.url + '/api' + path + '/exports/' + packageResult.export_id)).arrayBuffer());
    assert.deepEqual(readZip(downloaded, 25600).get(runtimePath), fixtureOgg);
    const manifest = JSON.stringify(packageResult.manifest);
    assert.ok(!manifest.includes(restricted.sha256) && !manifest.includes(restricted.reference_id) && !manifest.includes('private text'));
    corruptPackage = true;
    assert.equal((await api(app, path + '/exports', { revision_ids: [speechId] }, 502)).error.code, 'PACKAGE_HASH_MISMATCH');
    assert.equal((await submit(app, path, payload)).error.code, 'WORKER_MEDIA_MISMATCH');
  } finally {
    await app.close();
    await new Promise((accept) => bridge.close(accept));
  }
});

test('synthetic media serve deterministic signatures', () => {
  for (const [bytes, prefix] of [[mockGif(), 'GIF89a'], [mockWav(), 'RIFF']]) assert.equal(bytes.subarray(0, prefix.length).toString(), prefix);
  assert.equal(digest(mockPng(4)), digest(mockPng(4)));
  assert.notEqual(digest(mockPng(4)), digest(mockPng(5)));
});
