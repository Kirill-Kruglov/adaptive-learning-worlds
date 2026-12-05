import { digest, studioId } from './storage.mjs';
import { extensionFor, inspectMedia, maxMediaBytes, types } from './media.mjs';
import { authoringPackageSchema, revisionSchema } from './worker.mjs';
import { createZip } from './zip.mjs';

export class StudioError extends Error {
  constructor(status, code, message) { super(message); this.status = status; this.code = code; }
}
const fail = (status, code, message) => { throw new StudioError(status, code, message); };
const invalid = (message) => fail(400, 'INVALID_INPUT', message);
const now = () => new Date().toISOString();
const openJob = (job) => ['queued', 'running'].includes(job.status);
const rightsUnknown = 'Rights not recorded';
const validSlot = (value) => typeof value === 'string' && /^[a-zA-Z][a-zA-Z0-9_-]{0,39}$/.test(value);
const maxPackageBytes = 48 * 1024 * 1024;

function text(value, label, limit, required = false) {
  if ((value == null || value === '') && !required) return '';
  if (typeof value !== 'string' || value.length > limit || (required && !value.trim())) {
    invalid('Enter ' + label + ' with up to ' + limit + ' characters.');
  }
  return value.trim();
}

function list(value, label, limit) {
  if (value === undefined) return [];
  if (!Array.isArray(value) || value.length > limit) invalid('Choose up to ' + limit + ' ' + label + '.');
  return value;
}

function selected(items, key, id, label) {
  const item = items.find((value) => value[key] === id);
  if (!item) fail(404, 'NOT_FOUND', label + ' was not found in this project.');
  return item;
}

function projectById(index, id) {
  if (!Object.hasOwn(index.projects, id)) fail(404, 'NOT_FOUND', 'Project was not found.');
  return index.projects[id];
}

const revisionOf = (project, id) => selected(project.revisions, 'revision_id', id, 'Revision');
const referenceOf = (project, id) => selected(project.references, 'reference_id', id, 'Reference');
const profileOf = (project, id) => selected(project.profiles, 'profile_version_id', id, 'Profile version');
const jobOf = (project, id) => selected(project.jobs, 'job_id', id, 'Job');
const voiceBases = ['written-speaker-permission', 'licensed-synthetic-reference'];

function publicProfile(profile) {
  if (!profile.voice) return profile;
  const { voice, ...ordinary } = profile;
  return { ...ordinary, voice: { reference_id: voice.reference_id, basis: voice.basis, allow_synthesis: true, stock_voice: voice.stock_voice } };
}

function exportPath(revision, file) {
  return 'assets/' + revision.revision_id + '/' + file.slot + '.' + extensionFor(file.media_type);
}

const compactFile = (slot, media_type, kind, sha256, byte_length, license, original_name = '') => ({
  slot, media_type, kind, sha256, byte_length, license, filename: original_name || slot + '.' + extensionFor(media_type),
});

function revise(project, { parent, title, files, license, provenance, brief, worker_revision_id }) {
  const asset_id = parent?.asset_id ?? studioId('asset');
  const revision = {
    schema: revisionSchema, revision_id: studioId('revision'), asset_id, title,
    number: project.revisions.filter((item) => item.asset_id === asset_id).length + 1,
    parent_revision_id: parent?.revision_id ?? null,
    worker_revision_id: worker_revision_id ?? null,
    created_at: now(), files, license: new Set(files.map((file) => file.license)).size > 1 ? 'See rights for each file.' : license, provenance, brief,
  };
  project.revisions.push(revision);
  return revision;
}

function replaceSlot(files, file) {
  return files.map((current) => current.slot === file.slot ? file : current);
}

function exportRevision(project, revision) {
  const restricted = project.references.filter((ref) => ref.access_class === 'restricted');
  const privateIds = new Set(restricted.map((ref) => ref.reference_id));
  const privateHashes = new Set(restricted.map((ref) => ref.sha256));
  const privateProfiles = new Set(project.profiles.filter((profile) => profile.type === 'voice').map((profile) => profile.profile_version_id));
  const publicIds = (ids) => (ids ?? []).filter((id) => !privateProfiles.has(id));
  const details = revision.provenance;
  const parameters = Object.fromEntries(Object.entries(details.parameters ?? {}).filter(([key, value]) =>
    !/transcript|authorization|consent|voice_ref/i.test(key) && ['string', 'number', 'boolean'].includes(typeof value)
    && !privateIds.has(value) && !privateHashes.has(value)));
  return {
    ...revision,
    brief: revision.brief && { ...revision.brief, parameters,
      references: revision.brief.references.filter((item) => !privateIds.has(item.reference_id)),
      profile_version_ids: publicIds(revision.brief.profile_version_ids) },
    provenance: { source: details.source, backend_id: details.backend_id, model: details.model,
      parameters, elapsed_ms: details.elapsed_ms, resource_use: details.resource_use,
      reference_source: details.reference_source,
      input_hashes: (details.input_hashes ?? []).filter((item) => !privateHashes.has(item.sha256)),
      profile_version_ids: publicIds(details.profile_version_ids) },
    review: project.reviews[revision.revision_id].at(-1),
    files: revision.files.map((file) => ({ ...file, path: exportPath(revision, file) })),
  };
}

function checkedParameters(input) {
  if (input === undefined) return {};
  if (!input || typeof input !== 'object' || Array.isArray(input)) invalid('Provide generation settings as an object.');
  const result = Object.create(null);
  for (const [key, value] of Object.entries(input)) {
    if (!/^[a-z][a-z0-9_]{0,39}$/.test(key) || !['number', 'boolean', 'string'].includes(typeof value)
      || (typeof value === 'number' && !Number.isFinite(value)) || (typeof value === 'string' && value.length > 300)) {
      invalid('One generation setting is unsupported.');
    }
    result[key] = value;
  }
  if (Object.keys(result).length > 20) invalid('Use up to twenty generation settings.');
  if ('seed' in result && (!Number.isInteger(result.seed) || result.seed < 0 || result.seed > 2147483647)) {
    invalid('Use a whole repeat seed from 0 to 2,147,483,647.');
  }
  return result;
}

export class Studio {
  constructor(storage, worker) {
    this.storage = storage;
    this.worker = worker;
    this.queue = [];
    this.controllers = new Map();
    this.processing = false;
  }

  async open() {
    const index = await this.storage.read();
    if (Object.values(index.projects).some((project) => project.jobs.some(openJob))) {
      await this.storage.mutate((next) => {
        for (const project of Object.values(next.projects)) {
          for (const job of project.jobs.filter(openJob)) {
            Object.assign(job, { status: 'failed', phase: 'Interrupted', finished_at: now(),
              error: { code: 'INTERRUPTED', message: 'Studio closed before this job finished. You can submit the brief again.' } });
          }
        }
      });
    }
    return this;
  }

  capabilities() { return this.worker.capabilities(); }

  async projects() {
    const index = await this.storage.read();
    return Object.values(index.projects).map(({ project_id, name, description, created_at, updated_at }) =>
      ({ project_id, name, description, created_at, updated_at }));
  }

  create(body) {
    const name = text(body.name, 'a project name', 90, true);
    const description = text(body.description, 'a project description', 1000);
    return this.storage.mutate((index) => {
      const project_id = studioId('project');
      const created_at = now();
      const project = { project_id, name, description, created_at, updated_at: created_at,
        references: [], profiles: [], jobs: [], revisions: [], reviews: {}, exports: [], draft: null };
      index.projects[project_id] = project;
      return project;
    });
  }

  async project(id) {
    const project = projectById(await this.storage.read(), id);
    return { ...project, profiles: project.profiles.map(publicProfile) };
  }

  mutate(id, change) {
    return this.storage.mutate(async (index) => {
      const project = projectById(index, id);
      const result = await change(project, index);
      project.updated_at = now();
      return result;
    });
  }

  async importReference(id, body) {
    const filename = text(body.filename, 'a file name', 160, true).split(/[/\\]/).at(-1);
    if (!filename || !filename.trim()) invalid('Choose a file with a name.');
    const media_type = text(body.media_type, 'the media format', 90, true);
    const access_class = body.access_class ?? 'general';
    if (!['general', 'restricted'].includes(access_class)) invalid('Choose a known reference access level.');
    const consent_basis = text(body.consent_basis, 'a consent or synthetic-license basis', 1000, access_class === 'restricted');
    const raw = body.data_base64;
    if (typeof raw !== 'string' || raw.length > Math.ceil(maxMediaBytes / 3) * 4 || raw.length % 4 || !/^[A-Za-z0-9+/]+={0,2}$/.test(raw)) {
      invalid('Choose a supported file up to 12 MiB.');
    }
    const bytes = Buffer.from(raw, 'base64');
    if (bytes.toString('base64') !== raw) invalid('The selected file could not be read.');
    const kind = inspectMedia(bytes, media_type, body.kind);
    if (!kind) invalid('The file signature or media format is unsupported.');
    if (access_class === 'restricted' && kind !== 'audio') invalid('Restricted speaker references must be audio.');
    const sha256 = digest(bytes);
    return this.mutate(id, async (project, index) => {
      for (const other of Object.values(index.projects)) {
        const conflict = other.references.some((ref) => ref.sha256 === sha256 && ref.access_class !== access_class);
        const visible = access_class === 'restricted' && other.revisions.some((revision) => revision.files.some((file) => file.sha256 === sha256));
        if (conflict || visible) fail(409, 'ACCESS_CLASS_CONFLICT', 'These bytes already belong to a different access class.');
      }
      await this.storage.putMedia(bytes, access_class);
      const reference = {
        reference_id: studioId('reference'), filename, media_type, kind, access_class, sha256, byte_length: bytes.length,
        license: text(body.license, 'rights or licensing', 1000) || rightsUnknown,
        source: text(body.source, 'a reference source', 1000), consent_basis, created_at: now(),
      };
      project.references.push(reference);
      return reference;
    });
  }

  profile(id, body) {
    return this.mutate(id, (project) => {
      if (!['style', 'character', 'voice'].includes(body.type)) invalid('Choose a style, character or permitted voice profile.');
      const previous = body.previous_version_id ? profileOf(project, body.previous_version_id) : null;
      if (previous && previous.type !== body.type) invalid('Keep the existing profile type when editing.');
      const profile_id = previous?.profile_id ?? studioId('profile');
      const version = {
        profile_id, profile_version_id: studioId('profile-version'), previous_version_id: previous?.profile_version_id ?? null,
        number: project.profiles.filter((profile) => profile.profile_id === profile_id).length + 1,
        type: body.type, name: text(body.name, 'a profile name', 100, true),
        description: text(body.description, 'style directions', 3500, true), created_at: now(),
      };
      if (body.type === 'voice') {
        const voice = body.voice ?? {};
        const ref = referenceOf(project, voice.reference_id);
        if (ref.access_class !== 'restricted' || ref.media_type !== 'audio/wav' || voice.allow_synthesis !== true
          || !voiceBases.includes(voice.basis)) invalid('Choose a restricted WAV and confirm a permitted voice reference.');
        version.voice = { reference_id: ref.reference_id, basis: voice.basis, allow_synthesis: true,
          authorization_id: text(voice.authorization_id, 'the permission record name', 160, true),
          transcript: text(voice.transcript, 'the supplied reference transcript', 3500, true) };
        if (voice.stock_voice === 'kal16' && voice.basis === 'licensed-synthetic-reference') version.voice.stock_voice = 'kal16';
      }
      project.profiles.push(version);
      return publicProfile(version);
    });
  }

  async draft(id, body) {
    return this.mutate(id, (project) => {
      const refs = list(body.references, 'references', 12);
      const profiles = list(body.profile_version_ids, 'profile versions', 8);
      for (const ref of refs) referenceOf(project, ref);
      for (const profile of profiles) profileOf(project, profile);
      project.draft = {
        title: text(body.title, 'an asset name', 100), prompt: text(body.prompt, 'a brief', 6000), seed: text(String(body.seed ?? ''), 'a repeat seed', 10),
        color: text(body.color, 'an accent color', 7),
        option: text(body.option, 'an output option', 180), references: refs.slice(), profile_version_ids: profiles.slice(),
        roles: Object.fromEntries(refs.map((ref) => [ref, text(body.roles?.[ref], 'a reference role', 80)])),
      };
      return project.draft;
    });
  }

  async submit(id, body) {
    const caps = await this.capabilities();
    const backend = caps.backends.find((item) => item.id === body.backend_id && item.available);
    const operation = backend?.operations.find((item) => item.id === body.operation);
    if (!operation) invalid('Choose an output the connected worker supports.');
    const job = await this.mutate(id, (project) => {
      const title = text(body.title, 'an asset name', 100, true);
      const prompt = text(body.prompt, 'a brief', 6000, true);
      const parent = body.parent_revision_id ? revisionOf(project, body.parent_revision_id) : null;
      const target_slot = body.target_slot ?? null;
      if (parent && (!operation.supports_revision || !parent.files.some((file) => file.slot === target_slot))) {
        invalid('Choose a slot on the previous revision for this correction.');
      }
      if (!parent && target_slot) invalid('Choose a parent revision for a target slot.');
      if (parent && this.worker.mode === 'mock' && types[operation.media_type]?.kind !== parent.files.find((file) => file.slot === target_slot).kind) {
        invalid('Choose a correction output with the same media kind as the selected slot.');
      }
      const references = list(body.references, 'references', 12).map((entry) => {
        if (!entry || typeof entry !== 'object') invalid('Choose a reference and its role.');
        const ref = referenceOf(project, entry.reference_id);
        const role = (operation.reference_roles ?? []).find((item) => item.id === entry.role);
        if (!role || !role.media_kinds.includes(ref.kind) || !role.access_classes.includes(ref.access_class)
          || (role.media_types?.length && !role.media_types.includes(ref.media_type))) {
          invalid('The worker does not support that reference mode for this output.');
        }
        return { reference_id: ref.reference_id, role: entry.role };
      });
      if (new Set(references.map((ref) => ref.reference_id)).size !== references.length) invalid('Each job reference needs one role.');
      for (const role of operation.reference_roles ?? []) {
        const count = references.filter((entry) => entry.role === role.id).length;
        if (count < (role.min ?? 0) || count > (role.max ?? 12)) invalid('Choose the required number of ' + role.label + ' references.');
      }
      const profiles = list(body.profile_version_ids, 'profile versions', 8).map((item) => profileOf(project, item));
      if (new Set(profiles.map((profile) => profile.type)).size !== profiles.length) invalid('Choose at most one version of each profile type.');
      const voices = profiles.filter((profile) => profile.type === 'voice');
      if (operation.id === 'speech' && (voices.length !== 1 || !references.some((ref) =>
        ref.role === 'voice' && ref.reference_id === voices[0]?.voice.reference_id))) {
        invalid('Choose a permitted voice profile and its matching restricted reference for speech.');
      }
      if (operation.id !== 'speech' && voices.length) invalid('Choose a voice profile only for speech.');
      if (backend.id === 'flite-pacing' && voices[0]?.voice.stock_voice !== 'kal16') {
        invalid('Choose a licensed Kal16 stock voice profile for the stock speech pacing worker.');
      }
      const profile_version_ids = profiles.map((profile) => profile.profile_version_id);
      const parameters = checkedParameters(body.parameters);
      const entry = {
        job_id: studioId('job'), title, status: 'queued', progress: 0, phase: 'Waiting to start', error: null,
        created_at: now(), started_at: null, finished_at: null, output_revision_ids: [],
        request: { backend_id: backend.id, operation: operation.id, prompt, references, profile_version_ids,
          parameters, parent_revision_id: parent?.revision_id ?? null, target_slot },
      };
      project.jobs.push(entry);
      return entry;
    });
    this.queue.push({ id, jobId: job.job_id });
    void this.drain();
    return job;
  }

  async job(id, jobId) { return jobOf(await this.project(id), jobId); }

  async cancel(id, jobId) {
    const job = await this.mutate(id, (project) => {
      const current = jobOf(project, jobId);
      if (openJob(current)) Object.assign(current, { status: 'cancelled', phase: 'Cancelled in Studio', finished_at: now() });
      return current;
    });
    if (job.status === 'cancelled') this.controllers.get(jobId)?.abort();
    return job;
  }

  async drain() {
    if (this.processing) return;
    this.processing = true;
    try {
      while (this.queue.length) {
        const { id, jobId } = this.queue.shift();
        try { await this.runJob(id, jobId); }
        catch (error) {
          console.error('Studio could not update a job record:', error.message);
        }
      }
    } finally { this.processing = false; }
  }

  stopQueue() {
    this.queue.length = 0;
    for (const controller of this.controllers.values()) controller.abort();
  }

  async runJob(id, jobId) {
    const controller = new AbortController();
    this.controllers.set(jobId, controller);
    const mark = (edit) => this.mutate(id, (project) => {
      const job = jobOf(project, jobId);
      if (openJob(job)) Object.assign(job, edit);
      return job;
    });
    try {
      const started = await mark({ status: 'running', phase: 'Starting', started_at: now() });
      if (started.status !== 'running') return;
      const project = projectById(await this.storage.read(), id);
      const { request } = started;
      const references = request.references.map(({ reference_id, role }) => ({ ...referenceOf(project, reference_id), role }));
      const profiles = request.profile_version_ids.map((profileId) => profileOf(project, profileId));
      const parent = request.parent_revision_id ? revisionOf(project, request.parent_revision_id) : null;
      const output = await this.worker.generate({
        request, references, profiles, parent, signal: controller.signal,
        loadReference: (referenceId) => referenceOf(project, referenceId),
        readMedia: (reference) => this.storage.media(reference.sha256, reference.access_class),
        progress: (value, phase) => mark({ progress: value, phase }),
      });
      await this.mutate(id, async (latest, index) => {
        const job = jobOf(latest, jobId);
        if (job.status !== 'running') return;
        if (!output.files?.length || output.files.length > 12) throw new Error('The worker returned no usable media.');
        const stored = [];
        for (const file of output.files) {
          if (!validSlot(file.slot) || stored.some((item) => item.slot === file.slot)) throw new Error('The worker returned an invalid slot.');
          const kind = inspectMedia(file.bytes, file.media_type);
          if (!kind) throw new Error('The worker returned unsupported media.');
          const contentHash = digest(file.bytes);
          if (Object.values(index.projects).some((other) => other.references.some((ref) =>
            ref.access_class === 'restricted' && ref.sha256 === contentHash))) {
            throw new Error('The worker output repeats bytes held as a restricted source.');
          }
          const fileHash = await this.storage.putMedia(file.bytes);
          stored.push(compactFile(file.slot, file.media_type, kind, fileHash, file.bytes.length, file.license || output.license || rightsUnknown));
        }
        const target = parent && stored.find((file) => file.slot === request.target_slot);
        if (parent && !target) throw new Error('The worker did not return the requested correction slot.');
        const files = parent ? replaceSlot(parent.files, target) : stored;
        const revision = revise(latest, {
          parent, title: started.title, files, license: output.license || rightsUnknown, brief: request,
          provenance: { ...output.provenance, input_hashes: references.map(({ sha256, role }) => ({ sha256, role })),
            profile_version_ids: request.profile_version_ids, started_at: started.started_at },
          worker_revision_id: output.worker_revision_id,
        });
        Object.assign(job, { status: 'succeeded', progress: 1, phase: 'Ready for review', finished_at: now(),
          output_revision_ids: [revision.revision_id] });
      });
    } catch (error) {
      await mark({ status: 'failed', phase: 'Needs attention', finished_at: now(),
        error: { code: typeof error.code === 'string' ? error.code : 'WORKER_ERROR', message: String(error.message).slice(0, 420) } });
    } finally { this.controllers.delete(jobId); }
  }

  manual(id, body) {
    return this.mutate(id, (project) => {
      const reference = referenceOf(project, body.reference_id);
      if (reference.access_class !== 'general') invalid('A restricted reference cannot become an output asset.');
      const parent = body.parent_revision_id ? revisionOf(project, body.parent_revision_id) : null;
      const slot = parent ? body.target_slot : 'primary';
      if (parent && !parent.files.some((file) => file.slot === slot)) invalid('Choose a slot to replace.');
      const file = compactFile(slot, reference.media_type, reference.kind, reference.sha256, reference.byte_length, reference.license, reference.filename);
      return revise(project, {
        parent, title: text(body.title, 'an asset name', 100) || parent?.title || reference.filename,
        files: parent ? replaceSlot(parent.files, file) : [file], license: reference.license,
        provenance: { source: 'manual', reference_id: reference.reference_id, original_name: reference.filename,
          reference_source: reference.source, input_hashes: [{ sha256: reference.sha256, role: 'manual_replacement' }] },
        brief: null,
      });
    });
  }

  review(id, revisionId, body) {
    return this.mutate(id, async (project) => {
      const revision = revisionOf(project, revisionId);
      if (!['approved', 'rejected'].includes(body.decision)) invalid('Choose approve or reject.');
      const decision = { review_id: studioId('review'), revision_id: revisionId, decision: body.decision,
        notes: text(body.notes, 'an optional review note', 500), reviewed_at: now() };
      if (revision.worker_revision_id && this.worker.review) {
        try { await this.worker.review(revision.worker_revision_id, decision.decision, decision.notes); }
        catch (error) { fail(502, 'WORKER_REVIEW_FAILED', error.message); }
      }
      (project.reviews[revisionId] ??= []).push(decision);
      return decision;
    });
  }

  async output(id, hash) {
    if (!/^[a-f0-9]{64}$/.test(hash)) fail(404, 'NOT_FOUND', 'Media was not found.');
    const project = await this.project(id);
    const file = project.references.find((ref) => ref.sha256 === hash && ref.access_class === 'general')
      ?? project.revisions.flatMap((item) => item.files).find((ref) => ref.sha256 === hash);
    if (!file) fail(404, 'NOT_FOUND', 'Media was not found.');
    return { bytes: await this.storage.media(hash), media_type: file.media_type };
  }

  export(id, body) {
    return this.mutate(id, async (project) => {
      const ids = [...new Set(list(body.revision_ids, 'approved revisions', 25))].sort();
      if (!ids.length) invalid('Select at least one approved revision.');
      const revisions = ids.map((revisionId) => {
        const revision = revisionOf(project, revisionId);
        if (project.reviews[revisionId]?.at(-1)?.decision !== 'approved') {
          fail(409, 'NOT_APPROVED', 'Only approved revisions can be exported.');
        }
        return revision;
      });
      const totalBytes = revisions.flatMap(({ files }) => files).reduce((total, file) => total + file.byte_length, 0);
      if (totalBytes > maxPackageBytes) invalid('This package is larger than 48 MiB. Select fewer revisions.');
      const export_id = studioId('export');
      if (this.worker.exportRuntime && revisions.every((revision) => revision.worker_revision_id)) {
        if (revisions.length > 20) invalid('Select up to twenty Ubuntu-worker revisions for one runtime package.');
        let runtime;
        try { runtime = await this.worker.exportRuntime(revisions); }
        catch (error) { fail(502, error.code ?? 'WORKER_EXPORT_FAILED', error.message); }
        await this.storage.putExport(export_id, runtime.bytes);
        const record = { export_id, kind: 'runtime', manifest: runtime.manifest, manifest_sha256: runtime.manifest_sha256,
          sha256: digest(runtime.bytes), byte_length: runtime.bytes.length, revision_count: ids.length, created_at: now() };
        project.exports.push(record);
        return record;
      }
      const entries = [];
      const manifest = {
        schema: authoringPackageSchema, project_id: id, project_name: project.name,
        revisions: revisions.map((revision) => exportRevision(project, revision)),
      };
      for (const revision of manifest.revisions) {
        for (const file of revision.files) {
          const bytes = await this.storage.media(file.sha256);
          if (digest(bytes) !== file.sha256) fail(409, 'MEDIA_MISMATCH', 'A stored file no longer matches its recorded hash.');
          entries.push({ name: file.path, bytes });
        }
      }
      const manifestBytes = Buffer.from(JSON.stringify(manifest, null, 2) + '\n');
      const manifest_sha256 = digest(manifestBytes);
      const packageBytes = createZip([{ name: 'manifest.json', bytes: manifestBytes },
        { name: 'manifest.sha256', bytes: Buffer.from(manifest_sha256 + '  manifest.json\n') }, ...entries]);
      await this.storage.putExport(export_id, packageBytes);
      const record = { export_id, kind: 'authoring', manifest, manifest_sha256, sha256: digest(packageBytes), byte_length: packageBytes.length,
        revision_count: ids.length, created_at: now() };
      project.exports.push(record);
      return record;
    });
  }

  async exported(id, exportId) {
    const project = await this.project(id);
    selected(project.exports, 'export_id', exportId, 'Export');
    return this.storage.package(exportId);
  }
}
