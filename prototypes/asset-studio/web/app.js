import { request, uploadValue, portableValue } from './client.js';
import { compatible, generationInputs, latest, modal, options, outputLabel, shell, sourceInputs } from './view.js';

const root = document.getElementById('app');
const notice = document.getElementById('notice');
const emptyBrief = () => ({ title: '', option: '', prompt: '', references: [], profile_version_ids: [], roles: {}, dependencies: [], seed: '', color: '' });
const state = { capabilities: null, projects: [], project: null, tab: 'brief', reviewId: null, compareId: null, brief: emptyBrief() };
let working = false;
let noticeTimer;
let dialogContext;
let pollSequence = 0;

function show(message, error = false) {
  const dialog = document.querySelector('dialog[open] .dialog-error');
  if (error && dialog) {
    dialog.textContent = message;
    dialog.hidden = false;
    return;
  }
  clearTimeout(noticeTimer);
  notice.hidden = false;
  notice.textContent = message;
  notice.classList.toggle('error', error);
  if (!error) noticeTimer = setTimeout(() => { notice.hidden = true; }, 4600);
}
function draw() { root.innerHTML = shell(state); }
function projectPath(suffix = '') { return '/projects/' + state.project.project_id + suffix; }
async function updateProject() {
  state.project = await request(projectPath());
}
function selectReview(id) {
  const revision = state.project.revisions.find((item) => item.revision_id === id) ?? state.project.revisions.at(-1);
  state.reviewId = revision?.revision_id ?? null;
  state.compareId = revision?.parent_revision_id ?? null;
  state.reviewSlot = revision?.files.find((file) => file.slot === 'primary')?.slot ?? revision?.files[0]?.slot;
  state.tab = 'review';
}
function revision() {
  return state.project.revisions.find((item) => item.revision_id === state.reviewId) ?? state.project.revisions.at(-1);
}
function run(action) {
  if (working) return;
  working = true;
  pollSequence += 1;
  Promise.resolve().then(action).catch((error) => show(error.message, true)).finally(() => { working = false; });
}

async function openProject(id) {
  state.project = await request('/projects/' + id);
  state.tab = 'brief';
  state.reviewId = null;
  state.compareId = null;
  const draft = state.project.draft;
  state.brief = { ...emptyBrief(), ...(draft ?? {}) };
  if (!state.brief.option) state.brief.option = options(state.capabilities)[0]?.key ?? '';
  const url = new URL(location.href);
  url.searchParams.set('project', id);
  history.replaceState(null, '', url);
  draw();
}

function readBrief() {
  const form = document.getElementById('brief');
  if (!form) return state.brief;
  const data = new FormData(form);
  state.brief = {
    title: data.get('title'), prompt: data.get('prompt'), option: data.get('option'), seed: data.get('seed') ?? '', color: data.get('color') ?? '',
    dependencies: data.getAll('dependency'),
    ...readSources(form, data),
  };
  return state.brief;
}

function readSources(form, data = new FormData(form)) {
  return {
    profile_version_ids: data.get('profile') ? [data.get('profile')] : [], references: data.getAll('reference'),
    roles: Object.fromEntries(Array.from(form.querySelectorAll('[data-role]')).map((field) => [field.dataset.role, field.value])),
  };
}

function requestFor(brief) {
  const operation = options(state.capabilities).find((item) => item.key === brief.option);
  if (!operation) throw new Error('Choose an available output.');
  return {
    title: brief.title, prompt: brief.prompt, backend_id: operation.backend, operation: operation.id,
    references: brief.references.flatMap((id) => {
      const ref = state.project.references.find((item) => item.reference_id === id);
      const roles = ref ? compatible(operation, ref) : [];
      const role = roles.find((item) => item.id === brief.roles[id]) ?? roles[0];
      return role ? [{ reference_id: id, role: role.id }] : [];
    }),
    profile_version_ids: brief.profile_version_ids,
    ...(brief.dependencies ? { dependencies: brief.dependencies.map((id) => {
      const revision = state.project.revisions.find((item) => item.revision_id === id);
      return { asset_id: revision.asset_id, revision_id: id, sha256: revision.revision_sha256 };
    }) } : {}),
    parameters: operation.key === 'pillow-art/image-edit' && brief.color ? { color: brief.color }
      : brief.seed !== '' && ['mock', 'procedural-foley', 'qwen-tts', 'comfy-qwen-edit'].includes(operation.backend)
        ? { seed: Number(brief.seed) } : {},
  };
}

function correctionOptions(form) {
  const slot = dialogContext.revision.files.find((file) => file.slot === form.elements.target_slot.value);
  const kinds = { 'image/gif': 'animation' };
  const operations = {
    'image.still': ['image-edit'], 'image.sprite': ['image-edit', 'character'], 'audio.sfx': ['sound'],
    'audio.speech': ['speech'], 'animation.frames': ['flipbook'], 'animation.keyframes': ['keyframes'], 'media.clip': ['animation'],
  };
  const accepted = operations[dialogContext.revision.kind];
  const items = options(state.capabilities).filter((item) => item.supports_revision && (accepted
    ? accepted.includes(item.id) : (kinds[item.media_type] ?? item.media_type?.split('/')[0]) === slot.kind));
  const select = form.elements.option;
  const preferred = select.value || [dialogContext.revision.brief?.backend_id, dialogContext.revision.brief?.operation].join('/');
  select.replaceChildren();
  for (const item of items) select.add(new Option(outputLabel(item), item.key, false, item.key === preferred));
  if (!items.length) select.add(new Option('No worker supports this media correction', ''));
  form.querySelector('button[type="submit"]').disabled = !items.length;
  updateCorrectionSources(form);
}

function earlierSources(revision) {
  return { references: revision.brief?.references.map((ref) => ref.reference_id) ?? [],
    roles: Object.fromEntries(revision.brief?.references.map((ref) => [ref.reference_id, ref.role]) ?? []),
    profile_version_ids: revision.brief?.profile_version_ids ?? [] };
}

function updateCorrectionSources(form) {
  const fields = form.querySelector('#correction-sources');
  const data = new FormData(form);
  const previous = fields.children.length ? { ...readSources(form, data), color: data.get('color') ?? '', seed: data.get('seed') ?? '' }
    : { ...earlierSources(dialogContext.revision), color: dialogContext.revision.brief?.parameters.color ?? '', seed: '' };
  const option = options(state.capabilities).find((item) => item.key === form.elements.option.value);
  fields.innerHTML = option ? sourceInputs(state.project, previous, option) + generationInputs(option, previous) : '';
}

function openDialog(type, extra = {}) {
  if (state.tab === 'brief') readBrief();
  const previous = document.querySelector('#dialog');
  previous?.remove();
  dialogContext = extra;
  root.insertAdjacentHTML('beforeend', modal(type, state, extra));
  const dialog = document.getElementById('dialog');
  dialog.addEventListener('close', () => dialog.remove(), { once: true });
  if (type === 'correction' || type === 'replacement') {
    const form = dialog.querySelector('form');
    if (extra.revision.files.some((file) => file.slot === state.reviewSlot)) form.elements.target_slot.value = state.reviewSlot;
    if (type === 'correction') correctionOptions(form);
  }
  if (type === 'profile') setVoiceFields(dialog.querySelector('form'));
  dialog.showModal();
}

const post = (suffix, body) => request(projectPath(suffix), 'POST', body);
const values = (form) => Object.fromEntries(new FormData(form).entries());

function setVoiceFields(form) {
  const fields = form.querySelector('#voice-fields');
  fields.hidden = form.elements.type.value !== 'voice';
  for (const input of fields.querySelectorAll('select, textarea, input:not([name="stock_voice"])')) input.required = !fields.hidden;
}

async function importInput(data, restricted = false) {
  return post('/references', {
    ...await uploadValue(data.file), license: data.license, source: data.source, kind: data.kind || undefined,
    access_class: restricted ? 'restricted' : 'general', consent_basis: data.consent_basis,
  });
}

root.addEventListener('change', (event) => {
  const input = event.target;
  if (input.name === 'option' && input.form?.id === 'brief') {
    readBrief();
    draw();
    document.querySelector('#brief [name="option"]').focus();
  }
  if (input.id === 'active-revision') { selectReview(input.value); draw(); document.getElementById(input.id)?.focus(); }
  if (input.id === 'compare-revision') { state.compareId = input.value; draw(); document.getElementById(input.id)?.focus(); }
  if (input.id === 'review-slot') { state.reviewSlot = input.value; draw(); document.getElementById(input.id)?.focus(); }
  if (input.name === 'restricted') {
    const area = document.getElementById('consent');
    area.hidden = !input.checked;
    area.querySelector('textarea').required = input.checked;
  }
  if (input.name === 'target_slot' && input.form?.id === 'correction') correctionOptions(input.form);
  if (input.name === 'option' && input.form?.id === 'correction') updateCorrectionSources(input.form);
  if (input.name === 'type' && input.form?.id === 'save-profile') setVoiceFields(input.form);
});

root.addEventListener('click', (event) => {
  const button = event.target.closest('button');
  if (!button || button.disabled) return;
  const action = button.dataset;
  if ('close' in action) { document.getElementById('dialog')?.close(); return; }
  if (action.tab) {
    if (state.tab === 'brief') readBrief();
    state.tab = action.tab;
    if (action.tab === 'review' && !state.reviewId) selectReview();
    draw();
    return;
  }
  if (action.project) return run(() => openProject(action.project));
  if (action.dialog) {
    if (action.dialog === 'transfer') return run(async () => openDialog('transfer', { storage: await request('/storage') }));
    if (action.dialog === 'worker') return run(async () => {
      state.capabilities = await request('/capabilities');
      openDialog('worker');
    });
    const item = ['correction', 'replacement', 'license'].includes(action.dialog) ? revision() : null;
    return openDialog(action.dialog, { revision: item });
  }
  if (action.profileEdit) {
    return openDialog('profile', { profile: state.project.profiles.find((item) => item.profile_version_id === action.profileEdit) });
  }
  if (action.withdraw) return openDialog('withdraw', { grantId: action.withdraw });
  if (action.reviewId) { readBrief(); selectReview(action.reviewId); draw(); return; }
  if ('saveDraft' in action) return run(async () => {
    await post('/draft', readBrief());
    show('Brief saved in this project.');
  });
  if (action.manualRef) return run(async () => {
    const item = await post('/manual', { reference_id: action.manualRef });
    await updateProject();
    if (item.job_id) state.tab = 'jobs';
    else selectReview(item.revision_id);
    draw();
    show('Imported media is ready for review.');
  });
  if (action.cancel) return run(async () => {
    const job = await post('/jobs/' + action.cancel + '/cancel', {});
    await updateProject();
    draw();
    show(job.status === 'cancelled' ? 'Job cancelled in Studio.' : 'The job already finished.');
  });
  if (action.retry) {
    const job = state.project.jobs.find((item) => item.job_id === action.retry);
    const input = job.request;
    state.brief = {
      ...emptyBrief(), title: job.title, prompt: input.prompt, option: input.backend_id + '/' + input.operation,
      references: input.references.map((ref) => ref.reference_id), profile_version_ids: input.profile_version_ids,
      roles: Object.fromEntries(input.references.map((ref) => [ref.reference_id, ref.role])), seed: input.parameters.seed ?? '',
      color: input.parameters.color ?? '',
    };
    state.tab = 'brief';
    draw();
  }
});

root.addEventListener('submit', (event) => {
  event.preventDefault();
  const form = event.target;
  const submitter = event.submitter;
  const data = values(form);
  run(async () => {
    switch (form.id) {
      case 'new-project': {
        const project = await request('/projects', 'POST', data);
        state.projects = await request('/projects');
        await openProject(project.project_id);
        return show('Project created.');
      }
      case 'brief': {
        const brief = readBrief();
        await post('/draft', brief);
        await post('/jobs', requestFor(brief));
        await updateProject();
        state.tab = 'jobs';
        draw();
        return show('Generation queued.');
      }
      case 'import-reference':
        await importInput(data, data.restricted === 'on');
        await updateProject();
        draw();
        return show('Reference imported.');
      case 'save-profile':
        await post('/profiles', { name: data.name, description: data.description, type: dialogContext.profile?.type ?? data.type,
          previous_version_id: dialogContext.profile?.profile_version_id, voice: data.type === 'voice' ? {
            reference_id: data.voice_reference, authorization_id: data.voice_authorization,
            basis: data.voice_basis, transcript: data.voice_transcript, allow_synthesis: data.voice_allowed === 'on',
            stock_voice: data.stock_voice === 'on' ? 'kal16' : undefined,
            expires_at: data.voice_expiry ? new Date(data.voice_expiry + 'T23:59:59').toISOString() : undefined,
          } : undefined });
        await updateProject();
        draw();
        return show('Profile version saved.');
      case 'manual-asset': {
        const reference_id = data.file?.size ? (await importInput(data)).reference_id : data.reference_id;
        if (!reference_id) throw new Error('Choose a media file or an imported reference.');
        const item = await post('/manual', { reference_id, title: data.title,
          parent_revision_id: dialogContext.revision?.revision_id, target_slot: data.target_slot });
        await updateProject();
        if (item.job_id) state.tab = 'jobs';
        else selectReview(item.revision_id);
        draw();
        return show(dialogContext.revision ? 'Replacement saved as a new revision.' : 'Imported media is ready for review.');
      }
      case 'correction': {
        const parent = dialogContext.revision;
        const earlier = parent.brief;
        const input = requestFor({
          ...emptyBrief(), title: parent.title, option: data.option,
          prompt: (earlier?.prompt ? earlier.prompt.slice(0, 700) + '\n\n' : '') + data.prompt,
          ...readSources(form),
          color: data.color ?? '', seed: data.seed ?? '',
        });
        await post('/jobs', { ...input, parent_revision_id: parent.revision_id, target_slot: data.target_slot });
        await updateProject();
        state.tab = 'jobs';
        draw();
        return show('Correction queued. Earlier revisions are retained.');
      }
      case 'review-decision':
        await post('/revisions/' + revision().revision_id + '/review', { notes: data.notes, decision: submitter?.value });
        await updateProject();
        draw();
        return show(submitter?.value === 'approved' ? 'Revision approved.' : 'Revision rejected.');
      case 'license-clearance':
        await post('/revisions/' + dialogContext.revision.revision_id + '/license', {
          reviewer: data.reviewer, evidence: data.evidence, confirm_components: data.confirm_components === 'on',
        });
        await updateProject();
        draw();
        return show('Local runtime clearance recorded.');
      case 'withdraw-grant':
        await post('/grants/' + dialogContext.grantId + '/withdraw', { reason: data.reason });
        await updateProject();
        draw();
        return show('Voice permission withdrawn. Affected audio is withheld.');
      case 'import-package': {
        const result = await request('/packages/import', 'POST', {
          data_base64: await portableValue(data.package), expected_sha256: data.expected_sha256 || undefined,
        });
        state.projects = await request('/projects');
        if (result.project_ids.length) await openProject(result.project_ids[0]);
        else draw();
        return show('Package verified. ' + result.added + ' new records, ' + result.duplicates + ' identical records.');
      }
      case 'export': {
        const result = await post('/exports', {
          revision_ids: new FormData(form).getAll('revision'), kind: data.kind || undefined,
        });
        await updateProject();
        draw();
        const link = document.createElement('a');
        link.href = '/api' + projectPath('/exports/' + result.export_id);
        link.download = 'asset-studio-package.zip';
        link.click();
        return show('Package ready to download.');
      }
      default: return;
    }
  });
});

async function poll() {
  if (working || !state.project || document.hidden) return;
  const sequence = ++pollSequence;
  try {
    const next = await request(projectPath());
    if (sequence !== pollSequence || working || next.project_id !== state.project?.project_id) return;
    if (JSON.stringify(next) === JSON.stringify(state.project)) return;
    if (document.querySelector('dialog[open]') || (state.tab === 'review' && document.activeElement.closest('form,details'))) return;
    if (state.tab === 'brief') {
      const changed = next.revisions.at(-1)?.revision_id !== state.project.revisions.at(-1)?.revision_id;
      state.project = next;
      if (changed) document.getElementById('latest-card').innerHTML = latest(next);
      const count = document.querySelector('.tab-count');
      if (count) count.textContent = next.jobs.length;
    } else {
      // Refresh the status view without taking focus away from the matching job action.
      const active = document.activeElement;
      const key = ['cancel', 'reviewId', 'retry'].find((name) => active.dataset[name]);
      const value = key && active.dataset[key];
      state.project = next;
      draw();
      if (key) Array.from(root.querySelectorAll('button')).find((item) => item.dataset[key] === value)?.focus();
    }
  } catch {
    // The next explicit command reports connection issues. A background refresh keeps form input in place.
  }
}

try {
  [state.projects, state.capabilities] = await Promise.all([request('/projects'), request('/capabilities')]);
  const preferred = new URLSearchParams(location.search).get('project');
  const initial = state.projects.find((entry) => entry.project_id === preferred) ?? state.projects[0];
  if (initial) await openProject(initial.project_id);
  else draw();
  setInterval(poll, 950);
} catch (error) {
  draw();
  show(error.message, true);
}
