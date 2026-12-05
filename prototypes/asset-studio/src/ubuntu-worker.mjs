import { setTimeout } from 'node:timers/promises';
import { isDeepStrictEqual } from 'node:util';
import { digest } from './storage.mjs';
import { maxMediaBytes, types } from './media.mjs';
import { apiSchema, packageSchema, revisionSchema } from './worker.mjs';
import { createZip, readZip } from './zip.mjs';

const generalKinds = ['image', 'animation', 'audio', 'video'];
const workerAccess = { general: 'public', restricted: 'restricted-voice' };
const studioAccess = { public: 'general', general: 'general', 'restricted-voice': 'restricted', restricted: 'restricted' };
const maxPackageBytes = 48 * 1024 * 1024;
const ok = (value) => typeof value === 'string' && value.length > 0;
const supportedId = /^[a-z0-9][a-z0-9._-]{0,79}$/;
const runtimeRevision = /^rev-[a-f0-9]{32}$/;
const object = (value) => value && typeof value === 'object' && !Array.isArray(value);
const runtimeKeys = ['revision_id', 'asset_id', 'slot', 'path', 'sha256', 'media_type', 'bytes', 'media', 'rights', 'review_id'];
const token = (value) => encodeURIComponent(value);
const workerError = (code, message) => Object.assign(new Error(message), { code });

export function workerEndpoint(value) {
  let url;
  try { url = new URL(value); } catch {}
  if (!url || url.protocol !== 'http:' || !['127.0.0.1', 'localhost'].includes(url.hostname) || !url.port
    || url.username || url.password || url.search || url.hash || !['/', '/v1', '/v1/'].includes(url.pathname)) {
    throw new Error('Use an explicit loopback worker URL such as http://127.0.0.1:4260.');
  }
  return url.origin + '/v1';
}

function normalizeRole(raw) {
  if (typeof raw === 'string') return { id: raw, label: raw.replaceAll('_', ' '), media_kinds: generalKinds, access_classes: ['general'] };
  const id = raw.id ?? raw.role;
  if (!ok(id)) return null;
  const formats = raw.media_kinds ?? raw.media_types ?? raw.media ?? [];
  const media_kinds = [...new Set(formats.map((type) => types[type]?.kind ?? type).filter((type) => generalKinds.includes(type)))];
  const access = raw.access_classes ?? raw.access ?? raw.access_class ?? (id === 'voice' ? 'restricted-voice' : 'public');
  const access_classes = (Array.isArray(access) ? access : [access])
    .map((item) => studioAccess[item]).filter(Boolean);
  if (!media_kinds.length || !access_classes.length) return null;
  return { id, label: raw.label ?? id.replaceAll('_', ' '), media_kinds, access_classes,
    media_types: formats.filter((value) => value.includes('/')), min: raw.min ?? 0, max: raw.max ?? 12 };
}

function rolesFor(roles = []) {
  const entries = Array.isArray(roles) ? roles : Object.entries(roles).map(([id, spec]) => ({ ...spec, id }));
  return entries.map(normalizeRole).filter(Boolean);
}

export class UbuntuWorker {
  mode = 'ubuntu';

  constructor(base, { interval = 750, timeout = 20 * 60 * 1000 } = {}) {
    this.base = workerEndpoint(base);
    this.interval = interval;
    this.timeout = timeout;
    this.cache = { references: new Map(), profiles: new Map() };
  }

  async http(path, { body, signal, bytes = false, maxBytes = maxMediaBytes } = {}) {
    const timeout = AbortSignal.timeout(25000);
    const bound = signal ? AbortSignal.any([timeout, signal]) : timeout;
    let response;
    try {
      response = await fetch(this.base + path, {
        method: body === undefined ? 'GET' : 'POST', signal: bound, redirect: 'error',
        headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch (error) {
      if (signal?.aborted) throw error;
      throw workerError('WORKER_UNAVAILABLE', 'Studio could not reach the configured loopback worker.');
    }
    if (!response.ok) {
      const detail = await response.json().catch(() => null);
      const message = detail?.error?.message ?? detail?.message ?? 'The Ubuntu worker returned HTTP ' + response.status + '.';
      throw workerError(detail?.error?.code ?? 'WORKER_REJECTED', String(message).slice(0, 420));
    }
    if (bytes) {
      const chunks = [];
      let length = 0;
      for await (const chunk of response.body) {
        length += chunk.length;
        if (length > maxBytes) throw workerError('OUTPUT_TOO_LARGE', 'A worker download exceeds the local size limit.');
        chunks.push(chunk);
      }
      return Buffer.concat(chunks);
    }
    return response.json();
  }

  async capabilities() {
    try {
      const caps = await this.http('/capabilities');
      if (caps.schema !== apiSchema || !Array.isArray(caps.backends)) throw workerError('CONTRACT_MISMATCH', 'Worker capabilities do not match the confirmed v1 contract.');
      return {
        schema: apiSchema, mode: 'ubuntu', note: caps.note ?? 'The connected Ubuntu worker supplies these output and reference options.',
        backends: caps.backends.map((backend) => ({
          id: backend.id, label: backend.label, available: backend.available === true,
          unavailable_reason: backend.unavailable_reason,
          operations: (backend.operations ?? []).filter((operation) => types[operation.media_type]).map((operation) => ({
            ...operation,
            reference_roles: rolesFor(operation.reference_roles),
          })),
        })),
      };
    } catch (error) {
      return { schema: apiSchema, mode: 'ubuntu', note: error.message, backends: [] };
    }
  }

  async upload(reference, readMedia, signal) {
    if (this.cache.references.has(reference.reference_id)) return this.cache.references.get(reference.reference_id);
    const data = await this.http('/imports', { body: {
      filename: reference.filename, media_type: reference.media_type, data_base64: (await readMedia(reference)).toString('base64'),
      access_class: workerAccess[reference.access_class], license: reference.license, source: reference.source || 'Local Studio import',
    }, signal });
    if (!ok(data.reference_id) || data.sha256 !== reference.sha256 || data.media_type !== reference.media_type
      || studioAccess[data.access_class] !== reference.access_class) {
      throw workerError('IMPORT_MISMATCH', 'The worker did not confirm the reference hash and access class.');
    }
    this.cache.references.set(reference.reference_id, data.reference_id);
    return data.reference_id;
  }

  async pin(profile, loadReference, readMedia, signal) {
    if (this.cache.profiles.has(profile.profile_version_id)) return this.cache.profiles.get(profile.profile_version_id);
    const expected = [profile.type, profile.profile_id, profile.number].join('.');
    const existing = await this.http('/profiles/' + token(expected), { signal }).catch((error) => {
      if (error.code === 'not_found' || (error.code === 'WORKER_REJECTED' && error.message.includes('HTTP 404'))) return null;
      throw error;
    });
    if (existing?.profile_version_id === expected) {
      this.cache.profiles.set(profile.profile_version_id, expected);
      return expected;
    }
    const request = { type: profile.type, name: profile.profile_id, version: profile.number,
      description: profile.description, settings: { prompt: profile.description } };
    const previous = this.cache.profiles.get(profile.previous_version_id);
    if (previous) request.previous_version_id = previous;
    if (profile.type === 'voice') {
      const reference = loadReference(profile.voice.reference_id);
      request.settings = {
        reference_id: await this.upload(reference, readMedia, signal), authorization_id: profile.voice.authorization_id,
        allow_synthesis: true, basis: profile.voice.basis, transcript: profile.voice.transcript,
      };
      if (profile.voice.stock_voice) request.settings.stock_voice = profile.voice.stock_voice;
    }
    const data = await this.http('/profiles', { body: request, signal });
    if (data.profile_version_id !== expected) throw workerError('PROFILE_MISMATCH', 'The worker did not confirm the profile version.');
    this.cache.profiles.set(profile.profile_version_id, data.profile_version_id);
    return data.profile_version_id;
  }

  async generate({ request, references, profiles, parent, signal, readMedia, loadReference, progress }) {
    if (parent && !parent.worker_revision_id) {
      throw workerError('PARENT_NOT_ON_WORKER', 'Choose a revision created by the Ubuntu worker for this correction.');
    }
    const deadline = AbortSignal.timeout(this.timeout);
    const bound = AbortSignal.any([signal, deadline]);
    const refs = [];
    for (const reference of references) refs.push({
      reference_id: await this.upload(reference, readMedia, bound), role: reference.role,
    });
    const pinned = [];
    for (const profile of profiles) pinned.push(await this.pin(profile, loadReference, readMedia, bound));
    const body = { ...request, references: refs, profile_version_ids: pinned };
    if (parent) body.parent_revision_id = parent.worker_revision_id;
    else { delete body.parent_revision_id; body.target_slot = 'primary'; }

    let jobId;
    try {
      const job = await this.http('/jobs', { body, signal: bound });
      if (!ok(job.job_id)) throw workerError('INVALID_JOB', 'The worker did not return a job ID.');
      jobId = job.job_id;
      while (!bound.aborted) {
        const status = await this.http('/jobs/' + token(jobId), { signal: bound });
        if (status.status === 'succeeded') {
          if (status.output_revision_ids?.length !== 1) throw workerError('INVALID_OUTPUT', 'Studio expects one revision per job.');
          return await this.readRevision(status.output_revision_ids[0], request, bound);
        }
        if (['failed', 'cancelled'].includes(status.status)) {
          throw workerError(status.error?.code ?? 'WORKER_STOPPED', status.error?.message ?? 'The worker stopped this job.');
        }
        if (!['queued', 'running'].includes(status.status)) throw workerError('INVALID_STATUS', 'The worker returned an unknown job status.');
        await progress(Math.max(0, Math.min(1, Number(status.progress) || 0)), String(status.phase ?? status.status).slice(0, 160));
        await setTimeout(this.interval, undefined, { signal: bound });
      }
      bound.throwIfAborted();
    } catch (error) {
      if (deadline.aborted && !signal.aborted) throw workerError('WORKER_TIMEOUT', 'The worker did not finish within the Studio job window.');
      throw error;
    } finally {
      if (jobId && bound.aborted) await this.http('/jobs/' + token(jobId) + '/cancel', { body: {} }).catch(() => {});
    }
  }

  async readRevision(id, request, signal) {
    const item = await this.http('/revisions/' + token(id), { signal });
    if (item.schema !== revisionSchema || item.revision_id !== id || !Array.isArray(item.files) || !item.files.length || item.files.length > 12) {
      throw workerError('INVALID_REVISION', 'The worker did not return a supported revision.');
    }
    const files = [];
    for (const file of item.files) {
      if (!/^[a-f0-9]{64}$/.test(file.sha256) || !Number.isSafeInteger(file.byte_length) || file.byte_length <= 0 || file.byte_length > maxMediaBytes) {
        throw workerError('INVALID_FILE', 'The worker returned an invalid media hash or size.');
      }
      const bytes = await this.http('/media/' + file.sha256, { signal, bytes: true });
      if (bytes.length !== file.byte_length || digest(bytes) !== file.sha256) {
        throw workerError('WORKER_MEDIA_MISMATCH', 'The downloaded file did not match the worker’s recorded hash.');
      }
      files.push({ slot: file.slot, media_type: file.media_type, bytes,
        license: item.slots?.[file.slot]?.rights?.license });
    }
    return {
      files, license: typeof item.license === 'string' ? item.license : '',
      provenance: { source: 'ubuntu', backend_id: request.backend_id, worker_revision_id: id, parameters: request.parameters,
        worker_slots: item.provenance, metrics: item.metrics, master_and_runtime_slots: item.slots ?? null },
      worker_revision_id: id,
    };
  }

  review(revisionId, decision, notes) {
    return this.http('/revisions/' + token(revisionId) + '/review', { body: {
      decision, reviewer: 'Local Asset Studio reviewer', note: notes || 'Reviewed in local Asset Studio.',
    } });
  }

  async exportRuntime(revisions) {
    const ids = revisions.map((revision) => revision.worker_revision_id).sort();
    const record = await this.http('/exports', { body: { revision_ids: ids } });
    const manifest = record.manifest;
    if (!ok(record.export_id) || !/^[a-f0-9]{64}$/.test(record.sha256) || manifest?.schema !== packageSchema
      || Object.keys(manifest).length !== 2 || !Array.isArray(manifest.entries) || !manifest.entries.length || manifest.entries.length > 160) {
      throw workerError('PACKAGE_MISMATCH', 'The worker returned an unsupported runtime package.');
    }
    const archive = await this.http('/exports/' + token(record.export_id) + '/download', { bytes: true, maxBytes: maxPackageBytes });
    if (digest(archive) !== record.sha256) throw workerError('PACKAGE_HASH_MISMATCH', 'The runtime package did not match its recorded hash.');
    const contents = readZip(archive, maxPackageBytes);
    const manifestBytes = contents.get('manifest.json');
    if (!manifestBytes || !isDeepStrictEqual(JSON.parse(manifestBytes), manifest)) {
      throw workerError('PACKAGE_MISMATCH', 'The runtime package contains a different manifest.');
    }
    const expected = new Map(revisions.flatMap((revision) => revision.files.map((file) => [revision.worker_revision_id + '/' + file.slot, file])));
    const files = new Set(['manifest.json']);
    for (const item of manifest.entries) {
      if (!object(item) || Object.keys(item).length !== runtimeKeys.length || !runtimeKeys.every((key) => Object.hasOwn(item, key))
        || !runtimeRevision.test(item.revision_id) || !supportedId.test(item.asset_id) || !supportedId.test(item.slot)
        || !object(item.media) || !object(item.rights) || !ok(item.rights.license) || !ok(item.rights.source)
        || !/^rev-[a-f0-9]{32}[.][0-9]{6}$/.test(item.review_id) || !item.review_id.startsWith(item.revision_id + '.')) {
        throw workerError('PACKAGE_MISMATCH', 'The worker package entry does not match the supported manifest.');
      }
      const key = item.revision_id + '/' + item.slot;
      const file = expected.get(key);
      const match = /^media\/([a-f0-9]{64})\.(webp|ogg|mp4)$/.exec(item.path);
      const bytes = match && contents.get(item.path);
      const format = match && { webp: 'image/webp', ogg: 'audio/ogg', mp4: 'video/mp4' }[match[2]];
      if (!file || !bytes || item.sha256 !== file.sha256 || match[1] !== file.sha256
        || item.media_type !== format || file.media_type !== format || file.byte_length !== item.bytes
        || bytes.length !== item.bytes || digest(bytes) !== item.sha256) {
        throw workerError('PACKAGE_MEDIA_MISMATCH', 'A runtime package file does not match the reviewed revision.');
      }
      files.add(item.path);
      expected.delete(key);
    }
    if (expected.size || files.size !== contents.size) throw workerError('PACKAGE_MISMATCH', 'The runtime package contains unexpected or missing files.');
    const verifiedZip = createZip([...contents].map(([name, bytes]) => ({ name, bytes })));
    return { bytes: verifiedZip, manifest, manifest_sha256: digest(manifestBytes) };
  }
}
