import { expect, test } from '@playwright/test';
import { join } from 'node:path';
import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';

const url = process.env.STUDIO_OWNER_URL;
const fixtures = process.env.STUDIO_OWNER_FIXTURES;
const artifacts = process.env.STUDIO_OWNER_ARTIFACTS;
test.skip(!url || !fixtures || !artifacts, 'Set the local owner acceptance paths and URL.');
test.setTimeout(420_000);
test.use({ actionTimeout: 10_000 });
const tab = (page, label) => page.getByRole('navigation', { name: 'Project sections' }).getByRole('button', { name: label });
const dialog = (page) => page.getByRole('dialog');

test('Ubuntu owner workflow exercises the real registry and all media backends', async ({ page, request }) => {
  await mkdir(artifacts, { recursive: true, mode: 0o700 });
  await page.goto(url);
  const name = 'Owner acceptance ' + Date.now();
  await page.getByRole('button', { name: /New project/ }).first().click();
  await dialog(page).getByLabel('Project name').fill(name);
  await dialog(page).getByRole('button', { name: 'Create project' }).click();
  await expect(page.getByRole('heading', { name, exact: true })).toBeVisible();
  const project = new URL(page.url()).searchParams.get('project');
  const api = url + '/api/projects/' + project;
  async function imports(name, restricted = false) {
    await tab(page, 'References').click();
    await page.getByRole('button', { name: 'Import reference', exact: true }).click();
    await dialog(page).getByLabel('Media file').setInputFiles(join(fixtures, name));
    await dialog(page).getByLabel('Rights or license').fill(restricted ? 'Synthetic Kal16 stock audio, local review' : 'Original synthetic acceptance material');
    if (restricted) {
      await dialog(page).getByLabel('Restricted speaker reference').check();
      await dialog(page).getByLabel('Recorded permission or synthetic-license basis').fill('Stock Flite synthetic test phrase');
    }
    await dialog(page).getByRole('button', { name: 'Import file' }).click();
    await expect(dialog(page)).toHaveCount(0);
  }
  async function openJob(title) {
    const card = page.getByRole('article').filter({ has: page.getByRole('heading', { name: title, exact: true }) }).first();
    await expect(card.getByRole('button', { name: 'Open in review' })).toBeVisible({ timeout: 165_000 });
    await card.getByRole('button', { name: 'Open in review' }).click();
  }
  async function generate({ title, operation, prompt, refs = [], voice }) {
    await tab(page, 'Create').click();
    await page.getByLabel('Asset name').fill(title);
    await page.locator('#brief select[name="option"]').selectOption(operation);
    await page.locator('#brief textarea[name="prompt"]').fill(prompt);
    if (voice) await page.getByLabel('Voice profile').selectOption({ label: voice });
    for (const ref of refs) await page.getByRole('checkbox', { name: ref, exact: true }).check();
    await page.getByRole('button', { name: 'Submit generation' }).click();
    await openJob(title);
  }
  async function approve() {
    await page.getByRole('button', { name: 'Approve revision' }).click();
    await expect(page.locator('.compare-card').last().getByText('Approved', { exact: true })).toBeVisible();
  }
  await imports('lantern-reference.png');
  await generate({ title: 'Reference lantern', operation: 'comfy-qwen-edit/image-edit',
    prompt: 'Render the supplied lantern as matte teal ceramic. Preserve handle, lamp, and shape.', refs: ['lantern-reference.png'] });
  await expect(page.getByRole('img', { name: 'Reference lantern revision 1' })).toBeVisible();
  await page.getByRole('button', { name: 'Request correction' }).click();
  await dialog(page).getByLabel('What should change?').fill('Change teal glaze to terracotta and preserve the handle.');
  await dialog(page).getByRole('button', { name: 'Queue correction' }).click();
  await openJob('Reference lantern');
  await expect(page.getByRole('img', { name: 'Reference lantern revision 2' })).toBeVisible();
  await approve();
  await page.getByRole('button', { name: 'Replace a file' }).click();
  await dialog(page).getByLabel('Or use an imported reference').selectOption({ label: 'lantern-reference.png' });
  await dialog(page).getByRole('button', { name: 'Save as new revision' }).click();
  await openJob('Reference lantern');
  await expect(page.getByRole('img', { name: 'Reference lantern revision 3' })).toBeVisible();

  await imports('rest.png');
  await imports('jump.png');
  await generate({ title: 'Interactive hop', operation: 'pose-animation/flipbook',
    prompt: 'Make a transparent registered hop', refs: ['rest.png', 'jump.png'] });
  await expect(page.getByRole('img', { name: 'Interactive hop revision 1' })).toBeVisible();
  await approve();
  await generate({ title: 'Cutscene clip', operation: 'pose-animation/animation',
    prompt: 'Make a video preview of the hop', refs: ['rest.png', 'jump.png'] });
  await expect(page.getByLabel('Cutscene clip revision 1')).toBeVisible();
  await generate({ title: 'Keyframe source', operation: 'pose-animation/keyframes',
    prompt: 'Keep a reusable ordered pose sequence', refs: ['rest.png', 'jump.png'] });
  await expect(page.getByRole('img', { name: 'Keyframe source revision 1' })).toBeVisible();

  await generate({ title: 'Workshop chime', operation: 'procedural-foley/sound', prompt: 'A short confirmation chime' });
  await expect(page.getByLabel('Workshop chime revision 1')).toBeVisible();
  await approve();
  await page.getByRole('button', { name: 'Record runtime license clearance' }).click();
  await dialog(page).getByLabel('Reviewer').fill('Local technical acceptance');
  await dialog(page).getByLabel('License evidence').fill('Original procedural chime from project source, no external recording. Local test scope.');
  await dialog(page).getByLabel(/I reviewed source/).check();
  await dialog(page).getByRole('button', { name: 'Record clearance' }).click();
  await expect(page.getByRole('status')).toHaveText('Local runtime clearance recorded.');

  await imports('synthetic-voice.wav', true);
  await tab(page, 'Style profiles').click();
  await page.getByRole('button', { name: 'New profile' }).click();
  await dialog(page).getByLabel('Profile type').selectOption('voice');
  await dialog(page).getByLabel('Name', { exact: true }).fill('Synthetic workshop');
  await dialog(page).getByLabel('Directions').fill('Original synthetic acceptance voice');
  await dialog(page).getByLabel('Restricted WAV reference').selectOption({ label: 'Restricted voice reference.wav' });
  await dialog(page).getByLabel('Permission basis').selectOption('licensed-synthetic-reference');
  await dialog(page).getByLabel('Local permission record name').fill('Flite stock synthetic local review');
  await dialog(page).getByLabel('Permission expiry date').fill('2030-01-01');
  await dialog(page).getByLabel('Short reference transcript').fill('This is an original synthetic timing reference. Listen for the gentle chime, then move the little robot.');
  await dialog(page).getByLabel('Permission covers speech synthesis').check();
  await dialog(page).getByRole('button', { name: 'Create profile' }).click();
  await expect(dialog(page)).toHaveCount(0);
  await generate({ title: 'Spoken direction', operation: 'qwen-tts/speech',
    prompt: 'Set down the lantern. Listen for the chime.', voice: 'Synthetic workshop · v1',
    refs: ['Restricted voice reference.wav'] });
  await expect(page.getByLabel('Spoken direction revision 1')).toBeVisible();
  await approve();

  const transfer = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download package', exact: true }).click();
  const bundle = join(artifacts, 'gui-project.zip');
  await (await transfer).saveAs(bundle);
  await page.getByRole('button', { name: 'Storage & transfer' }).click();
  await dialog(page).getByLabel('Portable package').setInputFiles(bundle);
  await dialog(page).getByLabel(/Expected archive/).fill(createHash('sha256').update(await readFile(bundle)).digest('hex'));
  await dialog(page).getByRole('button', { name: 'Verify and import package' }).click();
  await expect(page.getByRole('status')).toHaveText(/Package verified. 0 new records/);
  const view = await (await request.get(api)).json();
  const lantern = view.revisions.filter((r) => r.title === 'Reference lantern');
  expect(lantern).toHaveLength(3);
  expect(new Set(lantern.map((r) => r.asset_id)).size).toBe(1);
  expect(view.revisions.map((r) => r.kind)).toEqual(expect.arrayContaining(
    ['image.still', 'animation.frames', 'media.clip', 'animation.keyframes', 'audio.sfx', 'audio.speech']));
  await writeFile(join(artifacts, 'gui-project-id.txt'), project);
  await page.screenshot({ path: join(artifacts, 'gui.png'), fullPage: true });
});

test('validated transfer through the GUI into a second registry', async ({ page }) => {
  const receiver = process.env.STUDIO_OWNER_RECEIVER;
  test.skip(!receiver, 'Provide a second unified GUI for transfer verification.');
  const project = await readFile(join(artifacts, 'gui-project-id.txt'), 'utf8');
  await page.goto(url + '/?project=' + project);
  await tab(page, 'Review').click();
  await page.getByLabel('Current revision').selectOption({ label: 'Workshop chime · r1' });
  await page.getByLabel('Package type').selectOption('runtime');
  const transfer = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download package', exact: true }).click();
  await (await transfer).saveAs(join(artifacts, 'gui-runtime-chime.zip'));

  const bundle = join(artifacts, 'gui-project.zip');
  await page.goto(receiver);
  await page.getByRole('button', { name: 'Storage & transfer' }).click();
  await dialog(page).getByLabel('Portable package').setInputFiles(bundle);
  await dialog(page).getByLabel(/Expected archive/).fill(createHash('sha256').update(await readFile(bundle)).digest('hex'));
  await dialog(page).getByRole('button', { name: 'Verify and import package' }).click();
  await expect(page.getByRole('status')).toHaveText(/Package verified. [1-9][0-9]* new records/);
  await page.goto(receiver + '/?project=' + project);
  await tab(page, 'Review').click();
  await expect(page.getByLabel('Current revision').locator('option')).toHaveCount(7);
  await page.getByLabel('Current revision').selectOption({ label: 'Reference lantern · r2' });
  await expect(page.getByRole('img', { name: 'Reference lantern revision 2' })).toBeVisible();
});
