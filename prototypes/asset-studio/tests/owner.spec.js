import { expect, test } from '@playwright/test';
import { mkdtemp, realpath, rm } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import { dirname, join, basename } from 'node:path';
import { createStudioServer } from '../server.mjs';
import { mockGif, mockPng, mockWav } from '../src/mock-media.mjs';
import { fixtureVideo } from './video-fixture.mjs';

const tab = (page, name) => page.getByRole('navigation', { name: 'Project sections' }).getByRole('button', { name });
const file = (name, mimeType, buffer) => ({ name, mimeType, buffer });
const dialog = (page) => page.getByRole('dialog');

async function createProject(page, app, name) {
  await page.goto(app.url);
  await page.getByRole('button', { name: 'New project', exact: true }).click();
  await dialog(page).getByLabel('Project name').fill(name);
  await dialog(page).getByRole('button', { name: 'Create project' }).click();
  await expect(page.getByRole('heading', { name, exact: true })).toBeVisible();
}
async function importFile(page, item, rights, kind = '') {
  await page.getByRole('button', { name: 'Import reference', exact: true }).click();
  await dialog(page).getByLabel('Media file').setInputFiles(item);
  if (rights) await dialog(page).getByLabel('Rights or license').fill(rights);
  if (kind) await dialog(page).getByLabel('Reference type').selectOption(kind);
  await dialog(page).getByRole('button', { name: 'Import file' }).click();
  await expect(page.getByRole('heading', { name: item.name, exact: true })).toBeVisible();
}

const studioTest = test.extend({
  studio: async ({}, use) => {
    const base = await realpath(tmpdir());
    const directory = await mkdtemp(join(base, 'asset-studio-browser-'));
    const studio = await createStudioServer({ workspace: directory, port: 0 });
    try { await use(studio); }
    finally {
      await studio.close();
      const target = await realpath(directory);
      if (dirname(target) === base && basename(target).startsWith('asset-studio-browser-')) await rm(target, { recursive: true });
    }
  },
});

studioTest('owner can import, version a profile, submit, correct, compare, approve, replace and export', async ({ page, studio }) => {
  const external = [];
  page.on('request', (req) => { if (!req.url().startsWith(studio.url + '/')) external.push(req.url()); });
  await createProject(page, studio, 'Evening lanterns');
  await page.getByRole('button', { name: 'Mock worker' }).click();
  await expect(dialog(page).getByText('Video generation', { exact: true })).toBeVisible();
  await dialog(page).getByRole('button', { name: 'Close' }).click();

  await tab(page, 'References').click();
  await importFile(page, file('lantern-style.png', 'image/png', mockPng(3)), 'Original test illustration');
  await expect.poll(() => page.getByRole('img', { name: 'lantern-style.png' }).evaluate((image) => image.naturalWidth)).toBeGreaterThan(0);
  await tab(page, 'Style profiles').click();
  await page.getByRole('button', { name: 'New profile' }).click();
  await dialog(page).getByLabel('Name', { exact: true }).fill('Soft evening');
  await dialog(page).getByLabel('Directions').fill('Soft outlines and a careful warm glow.');
  await dialog(page).getByRole('button', { name: 'Create profile' }).click();
  await page.getByRole('button', { name: 'Edit profile' }).click();
  await dialog(page).getByLabel('Directions').fill('Soft outlines, warm glow, and deep blue shadows.');
  await dialog(page).getByRole('button', { name: 'Save new version' }).click();
  await expect(page.getByText('style · v2')).toBeVisible();

  await tab(page, 'Create').click();
  await page.getByLabel('Asset name').fill('Small lantern');
  await page.getByLabel('Brief', { exact: true }).fill('Draw an original lantern under a crescent moon.');
  await page.getByLabel('Style profile').selectOption({ label: 'Soft evening · v2' });
  await page.getByLabel('lantern-style.png', { exact: true }).check();
  await page.getByRole('button', { name: 'Save brief' }).click();
  await expect(page.getByRole('status')).toHaveText('Brief saved in this project.');
  await page.reload();
  await expect(page.getByLabel('Asset name')).toHaveValue('Small lantern');
  await page.getByRole('button', { name: 'Submit generation' }).click();
  await expect(page.getByText('Ready to review', { exact: true })).toBeVisible();
  await page.getByRole('button', { name: 'Open in review' }).click();
  await expect(page.getByRole('img', { name: 'Small lantern revision 1' })).toBeVisible();
  await page.getByRole('button', { name: 'Request correction' }).click();
  await dialog(page).getByRole('combobox', { name: 'File to change' }).selectOption('detail');
  await dialog(page).getByLabel('What should change?').fill('Make the lantern glow softer.');
  await dialog(page).getByRole('button', { name: 'Queue correction' }).click();
  await expect(page.getByText('Ready to review', { exact: true })).toHaveCount(2);
  await page.getByRole('button', { name: 'Open in review' }).first().click();
  await expect(page.getByRole('img', { name: 'Small lantern revision 1' })).toBeVisible();
  await expect(page.getByRole('img', { name: 'Small lantern revision 2' })).toBeVisible();
  const previous = page.getByRole('img', { name: 'Small lantern revision 1' });
  const current = page.getByRole('img', { name: 'Small lantern revision 2' });
  await expect(current).toHaveAttribute('src', await previous.getAttribute('src'));
  await page.getByRole('combobox', { name: 'Compare file slot' }).selectOption('detail');
  await expect(current).not.toHaveAttribute('src', await previous.getAttribute('src'));
  await page.getByText('Provenance, licensing, and generation settings').click();
  await expect(page.getByText('deterministic-placeholder-v1', { exact: false }).first()).toBeVisible();
  await page.getByRole('button', { name: 'Reject revision' }).click();
  await expect(page.locator('.compare-card').getByText('Rejected', { exact: true })).toBeVisible();

  await page.getByRole('button', { name: 'Replace a file' }).click();
  await dialog(page).getByLabel('File to change').selectOption('detail');
  await dialog(page).getByLabel('Or use an imported reference').selectOption({ label: 'lantern-style.png' });
  await dialog(page).getByRole('button', { name: 'Save as new revision' }).click();
  await expect(page.getByRole('img', { name: 'Small lantern revision 3' })).toBeVisible();
  await page.getByRole('button', { name: 'Approve revision' }).click();
  await expect(page.locator('.compare-card').getByText('Approved', { exact: true })).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Download package', exact: true }).click();
  expect((await download).suggestedFilename()).toMatch(/\.zip$/);
  await expect(page.getByRole('link', { name: /Download saved package/ })).toBeVisible();
  expect(external).toEqual([]);
});

studioTest('owner previews images, animated GIFs, a playable video and audio; restricted audio stays private', async ({ page, studio }) => {
  await createProject(page, studio, 'Reference desk');
  await tab(page, 'References').click();
  await importFile(page, file('movement.gif', 'image/gif', mockGif(2)));
  await importFile(page, file('cue.wav', 'audio/wav', mockWav(2)));
  await importFile(page, file('clip.webm', 'video/webm', fixtureVideo));
  const gesture = page.getByRole('img', { name: 'movement.gif' });
  await expect.poll(() => gesture.evaluate((image) => image.naturalWidth)).toBe(112);
  await expect.poll(() => page.locator('audio').evaluate((audio) => audio.duration)).toBe(2);
  await expect.poll(() => page.locator('video').evaluate((video) => video.videoWidth)).toBe(40);
  await page.getByRole('button', { name: 'Import reference', exact: true }).click();
  await dialog(page).getByLabel('Media file').setInputFiles(file('voice.wav', 'audio/wav', mockWav(6)));
  await dialog(page).getByLabel('Restricted speaker reference').check();
  await dialog(page).getByLabel('Recorded permission or synthetic-license basis').fill('Synthetic fixture for local verification.');
  await dialog(page).getByRole('button', { name: 'Import file' }).click();
  const card = page.getByRole('article').filter({ has: page.getByRole('heading', { name: 'voice.wav' }) });
  await expect(card.getByText('Preview unavailable.', { exact: false })).toBeVisible();
  await expect(card.locator('audio')).toHaveCount(0);
  await tab(page, 'Create').click();
  await page.getByRole('combobox', { name: 'Output', exact: true }).selectOption({ label: 'Animation' });
  await expect(page.locator('.mode-card').getByText('Motion reference', { exact: false })).toBeVisible();
  await expect(page.getByLabel('voice.wav', { exact: true })).toBeDisabled();
});

studioTest('owner sees a cancelled job and an error submitted through the shared API', async ({ page, studio, request }) => {
  await createProject(page, studio, 'Queue test');
  const id = new URL(page.url()).searchParams.get('project');
  const endpoint = studio.url + '/api/projects/' + id;
  await page.getByLabel('Asset name').fill('Cancelled example');
  await page.getByLabel('Brief', { exact: true }).fill('Deliberately cancel this sample.');
  await page.getByRole('button', { name: 'Submit generation' }).click();
  await page.getByRole('button', { name: 'Cancel job' }).click();
  await expect(page.locator('.status-pill').filter({ hasText: 'Cancelled' })).toBeVisible();
  const example = await request.post(endpoint + '/jobs', { data: {
    title: 'Failed example', prompt: 'Failure fixture', backend_id: 'mock', operation: 'image',
    parameters: { simulate_failure: true },
  } });
  expect(example.status()).toBe(202);
  await expect(page.getByText('The mock worker was asked to demonstrate an error.')).toBeVisible();
  await page.getByRole('article').filter({ hasText: 'Failed example' }).getByRole('button', { name: 'Use brief again' }).click();
  await expect(page.getByLabel('Asset name')).toHaveValue('Failed example');
});
