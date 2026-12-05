const replacements = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' };
export const h = (value) => String(value ?? '').replace(/[&<>"']/g, (match) => replacements[match]);
export const checked = (value) => value ? ' checked' : '';
export const selected = (value) => value ? ' selected' : '';
const primary = (label, extra = '') => '<button class="button primary" ' + extra + '>' + label + '</button>';
const secondary = (label, extra = '') => '<button class="button secondary" ' + extra + '>' + label + '</button>';
const muted = (label) => '<span class="muted">' + h(label) + '</span>';
const date = (value) => value ? new Date(value).toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' }) : '—';
const size = (value) => value < 1024 * 1024 ? Math.max(1, Math.round(value / 1024)) + ' KiB' : (value / 1024 / 1024).toFixed(1) + ' MiB';
const reviewState = (project, revision) => project.reviews[revision.revision_id]?.at(-1)?.decision ?? 'pending';
const statusTitle = { queued: 'Queued', running: 'Working', succeeded: 'Ready to review', failed: 'Needs attention',
  cancelled: 'Cancelled', approved: 'Approved', rejected: 'Rejected', pending: 'Awaiting review' };
const pill = (status) => '<span class="status-pill ' + h(status) + '">' + h(statusTitle[status] ?? status) + '</span>';
const heading = (title, copy = '') => '<div class="section-heading"><h2>' + h(title) + '</h2>' + (copy ? '<p>' + h(copy) + '</p>' : '') + '</div>';
export const uploadAccept = '.png,.jpg,.jpeg,.webp,.gif,.wav,.mp3,.ogg,.webm,.mp4';
const kinds = { image: 'Image', animation: 'Animation', audio: 'Audio', video: 'Video' };

const paths = {
  project: (project) => '/api/projects/' + encodeURIComponent(project.project_id),
  media: (project, file) => paths.project(project) + '/media/' + encodeURIComponent(file.sha256),
};

export function options(capabilities) {
  return (capabilities?.backends ?? []).filter((backend) => backend.available).flatMap((backend) =>
    backend.operations.filter((operation) => operation.available !== false).map((operation) => ({
      ...operation, backend: backend.id, key: backend.id + '/' + operation.id, backendLabel: backend.label,
    }))
  );
}
export const compatible = (operation, reference) => (operation?.reference_roles ?? []).filter((role) =>
  role.media_kinds.includes(reference.kind) && role.access_classes.includes(reference.access_class)
  && (!role.media_types?.length || role.media_types.includes(reference.media_type))
);
export const outputLabel = (choice) => choice.backend === 'mock' ? choice.label : choice.label + ' · ' + choice.backendLabel;
const palette = { '#509898': 'Soft teal', '#315e49': 'Moss green', '#855447': 'Terracotta', '#5a4773': 'Dusky violet' };

export function generationInputs(choice, brief) {
  if (choice?.key === 'pillow-art/image-edit') {
    return '<label>Accent color<select name="color"><option value="">Worker default</option>'
      + Object.entries(palette).map(([color, label]) => '<option value="' + color + '"' + selected(brief.color === color) + '>' + label + '</option>').join('')
      + '</select></label>';
  }
  if (['mock', 'procedural-foley', 'qwen-tts', 'comfy-qwen-edit'].includes(choice?.backend)) {
    return '<details class="advanced"><summary>Optional repeat seed</summary><label>Repeat seed<input name="seed" type="number" min="0" max="2147483647" step="1" value="' + h(brief.seed) + '" /></label></details>';
  }
  return '';
}
const profilesLatest = (project) => project.profiles.filter((profile) => !project.profiles.some((other) =>
  other.profile_id === profile.profile_id && other.number > profile.number));

function preview(project, file, label, small = false) {
  if (!file) return '<div class="preview placeholder"><div class="placeholder-art" aria-hidden="true">✦</div><p>' + h(label) + '</p></div>';
  if (file.access_class === 'restricted') {
    return '<div class="preview placeholder"><b>Restricted reference</b><p>Stored separately. Preview unavailable.</p></div>';
  }
  const src = paths.media(project, file);
  const name = h(label);
  if (file.kind === 'audio') return '<div class="preview sound"><span aria-hidden="true" class="waveform">▂▅▇▃▆▂▅▇▃▅▂</span>'
    + '<audio src="' + src + '" aria-label="' + name + '" controls preload="metadata"></audio></div>';
  if (file.kind === 'video') return '<div class="preview"><video src="' + src + '" aria-label="' + name + '" controls playsinline preload="metadata"></video></div>';
  return '<div class="preview' + (small ? ' small-preview' : '') + '"><img src="' + src + '" alt="' + name + '" loading="lazy"></div>';
}

function workspaceSidebar(state) {
  return '<aside class="rail"><div class="rail-label">Projects</div><div class="project-list">'
    + state.projects.map((project) => '<button class="project-row" data-project="' + h(project.project_id) + '"'
      + (project.project_id === state.project?.project_id ? ' aria-current="page"' : '') + '><span class="project-icon" aria-hidden="true">▧</span><span>'
      + h(project.name) + '</span></button>').join('')
    + '</div><button class="button secondary new-project" data-dialog="project">＋ New project</button>'
    + (state.capabilities?.authority === 'unified' ? secondary('Storage & transfer', 'data-dialog="transfer"') : '') + '</aside>';
}

function appTop(state) {
  const isMock = state.capabilities?.mode === 'mock';
  return '<header class="app-top"><div class="wordmark"><span class="brand-icon" aria-hidden="true">◒</span> Asset Studio</div>'
    + '<button class="worker-button" data-dialog="worker"><span class="worker-dot" aria-hidden="true"></span>'
    + h(isMock ? 'Mock worker' : state.capabilities?.mode === 'ubuntu' ? 'Ubuntu worker' : 'Worker unavailable') + '</button></header>';
}

const tabs = { brief: 'Create', refs: 'References', profiles: 'Style profiles', jobs: 'Jobs', review: 'Review' };

export function shell(state) {
  const project = state.project;
  if (!project) {
    return appTop(state) + '<div class="layout">' + workspaceSidebar(state)
      + '<main class="content empty-project"><div class="placeholder-art" aria-hidden="true">◒</div><h1>Create an asset project</h1>'
      + '<p>Keep briefs, reference files, and candidate revisions together.</p>'
      + primary('New project', 'data-dialog="project"') + '</main></div>';
  }
  const current = Object.entries(tabs).map(([id, label]) => '<button class="tab" data-tab="' + id + '"'
    + (state.tab === id ? ' aria-current="page"' : '') + '>' + label + (id === 'jobs' ? ' <span class="tab-count">' + project.jobs.length + '</span>' : '') + '</button>').join('');
  return appTop(state) + '<div class="layout">' + workspaceSidebar(state) + '<main class="content">'
    + '<div class="project-heading"><h1>' + h(project.name) + '</h1>' + (project.description ? '<p>' + h(project.description) + '</p>' : '') + '</div>'
    + '<nav class="tabs" aria-label="Project sections">' + current + '</nav>'
    + '<div id="panel-content">' + panel(state) + '</div></main></div>';
}

export function panel(state) {
  switch (state.tab) {
    case 'refs': return references(state);
    case 'profiles': return profiles(state);
    case 'jobs': return jobs(state.project);
    case 'review': return review(state);
    default: return create(state);
  }
}

export function latest(project) {
  const newest = project.revisions.at(-1);
  const file = newest?.files.find(({ slot }) => slot === 'primary') ?? newest?.files[0];
  return heading('Latest candidate')
    + preview(project, file, newest?.title ?? 'Candidates appear here after a job or manual import.')
    + (newest ? '<div class="candidate-title"><div><b>' + h(newest.title) + '</b><p>Revision ' + newest.number + '</p></div>'
      + pill(reviewState(project, newest)) + '</div>'
      + secondary('Open in review', 'data-review-id="' + h(newest.revision_id) + '"') : '');
}

function create(state) {
  const { project, brief, capabilities } = state;
  const operations = options(capabilities);
  const choice = operations.find((op) => op.key === brief.option);
  return '<div class="create-columns"><section class="card brief-card">'
    + heading('New asset', 'Describe the result you want. Add references or a style when helpful.')
    + '<form id="brief"><div class="form-grid"><label>Asset name<input name="title" required maxlength="100" value="' + h(brief.title) + '" placeholder="Evening lantern illustration"></label>'
    + '<label>Output<select name="option" required><option value="">Choose an output</option>'
    + operations.map((op) => '<option value="' + h(op.key) + '"' + selected(brief.option === op.key) + '>' + h(outputLabel(op)) + '</option>').join('')
    + '</select></label></div><label>Brief<textarea name="prompt" rows="5" required maxlength="6000" placeholder="Describe the subject, mood, and details to keep.">'
    + h(brief.prompt) + '</textarea></label>' + sourceInputs(project, brief, choice, true) + generationInputs(choice, brief)
    + (capabilities?.authority === 'unified' && project.revisions.some((entry) => !entry.voice_restricted)
      ? '<details class="advanced"><summary>Pin revisions required for export</summary><fieldset class="ref-picker"><legend>Exact dependencies</legend>'
        + project.revisions.filter((entry) => !entry.voice_restricted).map((entry) =>
          '<label><input type="checkbox" name="dependency" value="' + h(entry.revision_id) + '"'
          + checked(brief.dependencies.includes(entry.revision_id)) + '>' + h(entry.title) + ' · r' + entry.number + '</label>'
        ).join('') + '</fieldset></details>' : '')
    + '<div class="form-actions">' + secondary('Save brief', 'type="button" data-save-draft') + primary('Submit generation', 'type="submit"') + '</div></form></section>'
    + '<aside class="create-side"><section class="card" id="latest-card">' + latest(project) + '</section>'
    + '<section class="card mode-card">' + heading('Available reference modes')
    + (choice ? choice.reference_roles.length ? '<ul>' + choice.reference_roles.map((role) => '<li>' + h(role.label)
      + ' <span>· ' + h((role.media_types?.length ? role.media_types : role.media_kinds.map((kind) => kinds[kind] ?? kind)).join(', '))
      + (role.max ? ' · ' + (role.min === role.max ? role.min : role.min + '–' + role.max) + ' files' : '')
      + (role.conditioning ? ' · ' + h(role.conditioning) : '') + '</span></li>').join('') + '</ul>'
      : '<p class="muted">This output works from the brief alone.</p>' : '<p class="muted">Choose an output to see supported modes.</p>')
    + (capabilities?.mode === 'mock' ? '<p class="worker-note">The mock produces sample media to test this workflow. It does not interpret reference content.</p>' : '')
    + '</section></aside></div>';
}

export function sourceInputs(project, brief, choice, importLink = false) {
  const forSpeech = choice?.id === 'speech';
  const profileOptions = profilesLatest(project).filter((item) => (item.type === 'voice') === forSpeech);
  const pinned = project.profiles.find((profile) => profile.profile_version_id === brief.profile_version_ids[0]);
  if (pinned && (pinned.type === 'voice') === forSpeech && !profileOptions.some((profile) => profile.profile_version_id === pinned.profile_version_id)) profileOptions.unshift(pinned);
  return '<label>' + (forSpeech ? 'Voice profile' : 'Style profile')
    + '<select name="profile"' + (forSpeech ? ' required' : '') + '><option value="">' + (forSpeech ? 'Choose permitted voice' : 'No profile') + '</option>'
    + profileOptions.map((profile) => '<option value="' + h(profile.profile_version_id) + '"' + selected(brief.profile_version_ids.includes(profile.profile_version_id)) + '>'
      + h(profile.name) + ' · v' + profile.number + '</option>').join('')
    + '</select></label><fieldset class="ref-picker"><legend>Use references</legend>'
    + (project.references.length ? project.references.map((file) => {
      const roles = compatible(choice, file);
      return '<div class="ref-choice"><label><input type="checkbox" name="reference" value="' + h(file.reference_id) + '"'
        + checked(brief.references.includes(file.reference_id)) + (roles.length ? '' : ' disabled') + '><span>' + h(file.filename) + '</span></label>'
        + (roles.length ? '<select aria-label="Reference role for ' + h(file.filename) + '" data-role="' + h(file.reference_id) + '">'
          + roles.map((role) => '<option value="' + h(role.id) + '"' + selected(brief.roles[file.reference_id] === role.id) + '>' + h(role.label) + '</option>').join('') + '</select>'
          : muted(choice ? 'Unsupported for this output' : 'Choose an output first')) + '</div>';
    }).join('') : '<p class="muted">No reference files in this project.</p>')
    + (importLink ? '<button type="button" class="link-button" data-tab="refs">Import references</button>' : '') + '</fieldset>';
}

function references({ project }) {
  return '<div class="section-bar">' + heading('Reference library', 'Bring in stills, clips, animations, and audio for this project.')
    + primary('Import reference', 'data-dialog="reference"') + '</div>'
    + (project.references.length ? '<div class="reference-grid">' + project.references.slice().reverse().map((file) =>
      '<article class="card reference-card">' + preview(project, file, file.filename, true) + '<div class="reference-details"><h3>'
      + h(file.filename) + '</h3><p>' + h(kinds[file.kind]) + ' · ' + size(file.byte_length) + (file.access_class === 'restricted' ? ' · Restricted' : '') + '</p>'
      + '<details><summary>Source and rights</summary><dl><dt>Source</dt><dd>' + h(file.source || 'Not supplied') + '</dd>'
      + '<dt>Rights</dt><dd>' + h(file.license) + '</dd>'
      + (file.consent_basis ? '<dt>Permission basis</dt><dd>' + h(file.consent_basis) + '</dd>' : '')
      + '<dt>SHA-256</dt><dd class="hash">' + h(file.sha256) + '</dd></dl></details>'
      + (file.access_class === 'general' ? secondary('Use as asset', 'data-manual-ref="' + h(file.reference_id) + '"') : '') + '</div></article>'
    ).join('') + '</div>' : '<div class="card empty-state">Imported references will appear here.</div>');
}

function profiles({ project }) {
  const latestItems = profilesLatest(project);
  return '<div class="section-bar">' + heading('Style profiles', 'Keep directions reusable. Each edit makes a new version.')
    + primary('New profile', 'data-dialog="profile"') + '</div>'
    + (latestItems.length ? '<div class="reference-grid profile-grid">' + latestItems.map((profile) =>
      '<article class="card"><div class="profile-label">' + h(profile.type) + ' · v' + profile.number + '</div><h3>' + h(profile.name)
      + '</h3><p class="free-text">' + h(profile.description) + '</p>'
      + secondary('Edit profile', 'data-profile-edit="' + h(profile.profile_version_id) + '"')
      + (profile.grant_id ? profile.withdrawn ? '<p>Voice permission withdrawn</p>'
        : secondary('Withdraw voice permission', 'data-withdraw="' + h(profile.grant_id) + '"') : '')
      + '<details><summary>Version history</summary><ul>' + project.profiles.filter((item) => item.profile_id === profile.profile_id).slice().reverse()
        .map((item) => '<li><strong>v' + item.number + ' · ' + h(item.name) + '</strong><p>' + h(item.description) + '</p></li>').join('')
      + '</ul></details></article>'
    ).join('') + '</div>' : '<div class="card empty-state">Saved style and character profiles will appear here.</div>');
}

function jobs(project) {
  return heading('Generation jobs', 'Follow the queue and open finished work for review.')
    + (project.jobs.length ? '<div class="job-stack">' + project.jobs.slice().reverse().map((job) =>
      '<article class="card job"><div class="job-main"><h3>' + h(job.title) + '</h3><p>' + h(job.phase) + ' · ' + h(date(job.created_at)) + '</p>'
      + (['running', 'queued'].includes(job.status) ? '<progress max="1" value="' + Number(job.progress) + '" aria-label="Job progress"></progress>' : '')
      + (job.error ? '<p class="error-text">' + h(job.error.message) + '</p>' : '') + '</div><div class="job-actions">' + pill(job.status)
      + (['running', 'queued'].includes(job.status) ? secondary('Cancel job', 'data-cancel="' + h(job.job_id) + '"') : '')
      + (job.output_revision_ids[0] ? secondary('Open in review', 'data-review-id="' + h(job.output_revision_ids[0]) + '"') : '')
      + (['failed', 'cancelled'].includes(job.status) ? secondary('Use brief again', 'data-retry="' + h(job.job_id) + '"') : '') + '</div></article>'
    ).join('') + '</div>' : '<div class="card empty-state">Submitted jobs will appear here.</div>');
}

function revisionPicker(items, id, label, value, allowEmpty) {
  return '<label>' + label + '<select id="' + id + '">'
    + (allowEmpty ? '<option value="">Choose an earlier revision</option>' : '') + items.map((revision) =>
      '<option value="' + h(revision.revision_id) + '"' + selected(value === revision.revision_id) + '>' + h(revision.title) + ' · r' + revision.number + '</option>'
    ).join('') + '</select></label>';
}

function revisionCard(project, item, label, showDetails, slotName) {
  if (!item) return '<article class="card compare-card"><p class="compare-caption">' + label + '</p>'
    + preview(project, null, 'Choose a revision to compare.') + '</article>';
  const slot = item.files.find((file) => file.slot === slotName);
  return '<article class="card compare-card"><p class="compare-caption">' + label + '</p>'
    + preview(project, slot, slot ? item.title + ' revision ' + item.number : 'This revision has no file in this slot.') + '<div class="candidate-title"><div><h3>' + h(item.title)
    + '</h3><p>Revision ' + item.number + ' · ' + h(date(item.created_at)) + '</p></div>' + pill(reviewState(project, item)) + '</div>'
    + (showDetails ? '<details class="provenance"><summary>Provenance, licensing, and generation settings</summary><dl>'
    + (item.asset_id ? '<dt>Logical asset</dt><dd>' + h(item.asset_id) + '</dd><dt>Representation</dt><dd>' + h(item.kind) + '</dd>' : '')
    + '<dt>Rights</dt><dd>' + h(item.license) + '</dd><dt>Source</dt><dd>' + h(item.provenance?.source ?? 'Unknown') + '</dd>'
      + '<dt>Backend / model</dt><dd>' + h([item.provenance?.backend_id, item.provenance?.model].filter(Boolean).join(' / ') || 'Manual import') + '</dd>'
      + '<dt>Brief</dt><dd>' + h(item.brief?.prompt ?? 'Manual import') + '</dd><dt>Parameters and provenance</dt><dd><pre>'
      + h(JSON.stringify(item.provenance, null, 2)) + '</pre></dd></dl><ul>'
      + item.files.map((file) => '<li><strong>' + h(file.slot) + '</strong> ' + size(file.byte_length)
        + ' <a href="' + paths.media(project, file) + '" target="_blank" rel="noopener">Open file</a><span class="hash">' + h(file.sha256) + '</span>'
        + '<span class="muted">' + h(file.license ?? item.license) + '</span></li>').join('')
      + '</ul></details>' : '') + '</article>';
}

function review(state) {
  const { project, reviewId, compareId } = state;
  const items = project.revisions.slice().reverse();
  const current = items.find((item) => item.revision_id === reviewId) ?? items[0];
  const older = items.find((item) => item.revision_id === compareId);
  const slots = [...new Set([...(current?.files ?? []), ...(older?.files ?? [])].map((file) => file.slot))];
  const activeSlot = slots.includes(state.reviewSlot) ? state.reviewSlot : slots[0];
  const approved = items.filter((item) => reviewState(project, item) === 'approved');
  const unified = state.capabilities?.authority === 'unified';
  const choices = unified ? items.filter((item) => !item.voice_restricted) : approved;
  const selectedReview = current && project.reviews[current.revision_id]?.at(-1);
  return '<div class="section-bar">' + heading('Review assets', 'Compare versions, make a correction, or record a decision.')
    + secondary('Import a finished asset', 'data-dialog="manual"') + '</div>'
    + (current ? '<div class="compare-pickers">' + revisionPicker(items, 'compare-revision', 'Compare with', older?.revision_id, true)
      + revisionPicker(items, 'active-revision', 'Current revision', current.revision_id, false)
      + (slots.length > 1 ? '<label>Compare file slot<select id="review-slot">' + slots.map((slot) => '<option' + selected(activeSlot === slot) + '>' + h(slot) + '</option>').join('') + '</select></label>' : '') + '</div>'
      + '<div class="compare-grid">' + revisionCard(project, older, 'Comparison', false, activeSlot) + revisionCard(project, current, 'Current', true, activeSlot) + '</div>'
      + '<div class="review-actions card"><form id="review-decision"><label>Review note<input name="notes" maxlength="500" placeholder="Optional" value="'
      + h(selectedReview?.notes ?? '') + '"></label><div class="activity-actions">'
      + primary('Approve revision', 'name="decision" value="approved"') + secondary('Reject revision', 'name="decision" value="rejected"')
      + secondary('Request correction', 'type="button" data-dialog="correction"')
      + (!unified || ['image.still', 'image.sprite', 'media.clip', 'audio.sfx'].includes(current.kind)
        ? secondary('Replace a file', 'type="button" data-dialog="replacement"') : '')
      + (unified && !current.voice_restricted ? secondary('Record runtime license clearance', 'type="button" data-dialog="license"') : '') + '</div></form></div>'
      : '<div class="card empty-state">Generate an asset or import finished media to start reviewing.</div>')
    + '<section class="card exports"><div class="section-bar">' + heading('Export approved work', 'Download a package with files and a verified manifest.') + '</div>'
    + (choices.length || unified ? '<form id="export">'
      + (unified ? '<label>Package type<select name="kind"><option value="project">Portable project</option><option value="asset">Portable selected assets</option><option value="runtime">Approved runtime derivatives</option></select></label><p>Portable transfers omit restricted speech. Runtime export requires exact review and license clearance.</p>' : '')
      + '<div class="export-choices">' + choices.map((item) =>
      '<label><input type="checkbox" name="revision" value="' + h(item.revision_id) + '"' + checked(!unified || item === current) + '>' + h(item.title) + ' · r' + item.number + '</label>'
    ).join('') + '</div>' + primary('Download package', 'type="submit"') + '</form>' : '<p class="muted">Approve a revision to include it in a package.</p>')
    + project.exports.slice().reverse().map((item) => '<a class="download" href="' + paths.project(project) + '/exports/' + h(item.export_id)
      + '">Download saved package · ' + (item.kind === 'runtime' ? 'Runtime' : 'Authoring') + ' · ' + item.revision_count + ' revisions · ' + h(date(item.created_at)) + '</a>').join('') + '</section>';
}

const chooseFile = () => '<label>Media file<input name="file" type="file" accept="' + uploadAccept + '"></label>';
const rights = () => '<label>Rights or license<input name="license" maxlength="1000" placeholder="Ownership, agreement, or license"></label>'
  + '<label>Original source<input name="source" maxlength="1000" placeholder="Where this file came from"></label>';

function dialog(title, content) {
  return '<dialog id="dialog" aria-labelledby="dialog-title"><div class="dialog-title"><h2 id="dialog-title">' + h(title) + '</h2>'
    + '<button type="button" class="icon-button" data-close aria-label="Close">×</button></div>'
    + '<p class="dialog-error error-text" role="alert" hidden></p>' + content + '</dialog>';
}
const form = (id, content, submit) => '<form id="' + id + '">' + content
  + '<div class="form-actions">' + secondary('Cancel', 'type="button" data-close') + primary(submit, 'type="submit"') + '</div></form>';
const library = (project) => '<label>Or use an imported reference<select name="reference_id"><option value="">Choose a reference</option>'
  + project.references.filter((item) => item.access_class === 'general').map((file) => '<option value="' + h(file.reference_id) + '">' + h(file.filename) + '</option>').join('')
  + '</select></label>';
const slots = (revision) => '<label>File to change<select name="target_slot">' + revision.files.map((file) =>
  '<option value="' + h(file.slot) + '">' + h(file.slot) + ' · ' + h(kinds[file.kind]) + '</option>'
).join('') + '</select></label>';

export function modal(type, state, context = {}) {
  const { project, capabilities } = state;
  if (type === 'transfer') return dialog('Storage and transfer', form('import-package',
    '<p class="free-text">' + h(context.storage.root) + '</p><p>' + size(context.storage.used_bytes) + ' stored · '
    + size(context.storage.available_bytes) + ' free on this volume</p>'
    + '<label>Portable package<input name="package" type="file" accept=".zip" required></label>'
    + '<label>Expected archive SHA-256 (optional)<input name="expected_sha256" pattern="[a-f0-9]{64}"></label>', 'Verify and import package'));
  if (type === 'license') return dialog('Local runtime license clearance', form('license-clearance',
    '<p>Clearance applies to this exact revision for local runtime use.</p><label>Reviewer<input name="reviewer" required></label>'
    + '<label>License evidence<textarea name="evidence" required></textarea></label>'
    + '<label class="checkbox-row"><input name="confirm_components" type="checkbox" required> I reviewed source, model component and output terms.</label>', 'Record clearance'));
  if (type === 'withdraw') return dialog('Withdraw voice permission', form('withdraw-grant',
    '<p>This stops new synthesis and withholds existing audio related to this permission.</p>'
    + '<label>Reason<textarea name="reason" required></textarea></label>', 'Withdraw permission'));
  if (type === 'project') return dialog('New project', form('new-project',
    '<label>Project name<input name="name" maxlength="90" required></label><label>Description<textarea name="description" rows="3" maxlength="1000"></textarea></label>', 'Create project'));
  if (type === 'worker') return dialog('Worker capabilities',
    '<p>' + h(capabilities?.note ?? 'No worker capability response.') + '</p>'
    + (capabilities?.backends ?? []).map((backend) => '<section class="capability"><h3>' + h(backend.label) + (backend.available ? '' : ' · Unavailable')
      + '</h3>' + (backend.unavailable_reason ? '<p>' + h(backend.unavailable_reason) + '</p>' : '') + '<ul>' + backend.operations.map((op) => '<li><b>' + h(op.label) + '</b> · '
        + h((op.reference_roles ?? []).length ? op.reference_roles.map((role) => role.label + ' (' + role.media_kinds.join(', ') + ')').join(', ')
          : op.reason ?? 'No reference modes') + '</li>').join('') + '</ul></section>').join(''));
  if (type === 'reference') return dialog('Import reference', form('import-reference',
    chooseFile() + '<label>Reference type<select name="kind"><option value="">Detect from format</option><option value="animation">Animation (GIF or WebP)</option></select></label>'
    + rights() + '<label class="checkbox-row"><input type="checkbox" name="restricted"> Restricted speaker reference</label>'
    + '<div id="consent" hidden><label>Recorded permission or synthetic-license basis<textarea name="consent_basis" rows="3" maxlength="1000"></textarea></label></div>',
    'Import file'));
  if (type === 'profile') {
    const item = context.profile;
    const voice = item?.type === 'voice';
    return dialog(item ? 'Edit profile' : 'New profile', form('save-profile',
      '<label>Profile type<select name="type"><option value="style">Style</option><option value="character"'
      + selected(item?.type === 'character') + '>Character</option><option value="voice"' + selected(voice) + '>Permitted voice</option></select></label>'
      + '<label>Name<input name="name" maxlength="100" required value="' + h(item?.name) + '"></label>'
      + '<label>Directions<textarea name="description" rows="4" maxlength="3500" required>' + h(item?.description) + '</textarea></label>'
      + '<div id="voice-fields"' + (voice ? '' : ' hidden') + '><label>Restricted WAV reference<select name="voice_reference"><option value="">Choose a reference</option>'
      + project.references.filter((ref) => ref.access_class === 'restricted' && ref.media_type === 'audio/wav').map((ref) =>
        '<option value="' + h(ref.reference_id) + '"' + selected(item?.voice?.reference_id === ref.reference_id) + '>' + h(ref.filename) + '</option>').join('')
      + '</select></label><label>Permission basis<select name="voice_basis"><option value="written-speaker-permission">Written speaker permission</option>'
      + '<option value="licensed-synthetic-reference"' + selected(item?.voice?.basis === 'licensed-synthetic-reference') + '>Licensed synthetic reference</option></select></label>'
      + '<label>Local permission record name<input name="voice_authorization" maxlength="160"></label>'
      + (capabilities?.authority === 'unified' ? '<label>Permission expiry date<input name="voice_expiry" type="date"></label>' : '')
      + '<label>Short reference transcript<textarea name="voice_transcript" rows="3" maxlength="3500"></textarea></label>'
      + '<label class="checkbox-row"><input type="checkbox" name="voice_allowed"> Permission covers speech synthesis</label>'
      + '<label class="checkbox-row"><input type="checkbox" name="stock_voice"' + checked(item?.voice?.stock_voice === 'kal16')
      + '> Licensed Kal16 stock sample for the stock speech pacing worker</label></div>',
      item ? 'Save new version' : 'Create profile'));
  }
  if (type === 'manual' || type === 'replacement') {
    const item = context.revision;
    return dialog(item ? 'Replace a file' : 'Import a finished asset', form('manual-asset',
      (item ? slots(item) : '<label>Asset name<input name="title" maxlength="100"></label>') + chooseFile() + library(project) + rights()
      + '<p class="muted">' + (item ? 'The previous revision and files in other slots are retained.' : 'Imported media will be ready to review.') + '</p>',
      item ? 'Save as new revision' : 'Import asset'));
  }
  const revision = context.revision;
  return dialog('Request correction', form('correction',
    slots(revision) + '<label>What should change?<textarea name="prompt" rows="5" required maxlength="3500" placeholder="Keep the composition. Make the lantern glow softer."></textarea></label>'
    + '<label>Generate with<select name="option"></select></label><div id="correction-sources"></div>'
    + '<p class="muted">The earlier revision stays available for comparison.</p>', 'Queue correction'));
}
