import { expect, test } from '@playwright/test';
import { exportFixture } from './browser-helpers.js';

const ready = (page) => expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true');
const openTray = (page) => page.getByRole('button', { name: 'Pond play', exact: true }).click();

test('optional patterns accept free choices and do not add evidence to the existing export', async ({ page }) => {
  await page.goto('/');
  await ready(page);
  await expect(page.locator('#activities')).toBeHidden();
  await page.locator('#frog-target').press('Enter');

  await page.getByRole('button', { name: 'Pond play', exact: true }).press('Enter');
  await page.getByRole('button', { name: 'Pattern path' }).press('Enter');
  const row = page.getByRole('list', { name: 'Pattern row' });
  await page.getByRole('button', { name: 'ABB starter' }).click();
  await expect(row.locator('[data-kind]')).toHaveCount(5);
  // A stone differs from the starter unit. It is still placed without grading.
  await page.getByRole('button', { name: 'Add stone' }).press('Enter');
  await expect(row.locator('[data-kind]').last()).toHaveAttribute('data-kind', 'stone');
  await page.getByRole('button', { name: 'Undo' }).click();
  await expect(row.locator('[data-kind]')).toHaveCount(5);
  await page.getByRole('button', { name: 'AAB starter' }).click();
  await expect(row.locator('[data-kind]')).toHaveCount(4);
  await page.getByRole('button', { name: 'ABC starter' }).click();
  await expect(row.locator('[data-kind]').nth(2)).toHaveAttribute('data-kind', 'stone');

  await page.getByRole('button', { name: 'Back to pond' }).press('Enter');
  await expect(page.getByRole('button', { name: 'Pond play', exact: true })).toBeFocused();
  const { observations } = await exportFixture(page);
  expect(observations.map(({ object_id, assistance }) => [object_id, assistance])).toEqual([['frog', 'unknown']]);
});

test('ripple stations show near and far reach and an outside boundary', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await ready(page);
  await openTray(page);
  await page.getByRole('button', { name: 'Near', exact: true }).click();
  await expect(page.getByRole('img', { name: 'The ripple can reach the leaf.' })).toBeVisible();
  await page.getByRole('button', { name: 'Far', exact: true }).click();
  await expect(page.getByRole('img', { name: 'The ripple can reach the leaf.' })).toBeVisible();
  await page.getByRole('button', { name: 'Out of reach', exact: true }).click();
  await expect(page.getByRole('img', { name: 'The ripple stops short of the leaf.' })).toBeVisible();
  await expect(page.getByRole('button', { name: 'Reduce motion' })).toHaveAttribute('aria-pressed', 'true');
  expect((await exportFixture(page)).observations).toEqual([]);
});

test('touch can sort, reassign and return to the pond on a narrow landscape viewport', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true });
  try {
    const page = await context.newPage();
    await page.goto('/');
    await ready(page);
    await page.getByRole('button', { name: 'Pond play', exact: true }).tap();
    await page.getByRole('button', { name: 'Sort baskets' }).tap();
    await page.getByRole('button', { name: 'small frog' }).tap();
    await page.getByRole('button', { name: 'Middle basket' }).tap();
    const middle = page.getByRole('group', { name: 'Middle basket' });
    await expect(middle.getByRole('button', { name: 'small frog' })).toBeVisible();
    await page.getByRole('button', { name: 'small stone' }).tap();
    await page.getByRole('button', { name: 'Middle basket' }).tap();
    await expect(middle.getByRole('button', { name: 'small stone' })).toBeVisible();
    await middle.getByRole('button', { name: 'small frog' }).tap();
    await page.getByRole('button', { name: 'Left basket' }).tap();
    await expect(page.getByRole('group', { name: 'Left basket' }).getByRole('button', { name: 'small frog' })).toBeVisible();
    await page.getByRole('button', { name: 'Caregiver' }).tap();
    await expect(page.locator('[data-prompt]')).toHaveText(/what goes together/);
    await expect(page.locator('[data-offline]')).toHaveText(/sort large pictures/);
    await page.getByRole('button', { name: 'Back to pond' }).tap();
    await expect(page.locator('#activities')).toBeHidden();
    await page.locator('#frog-target').tap();
    expect((await exportFixture(page)).observations.map(({ object_id }) => object_id)).toEqual(['frog']);
  } finally {
    await context.close();
  }
});

test('a created row plays distinct cues in order and still shows the beat when muted', async ({ page }) => {
  await page.addInitScript(() => {
    window.pondCuePitches = [];
    const start = AudioParam.prototype.setValueAtTime;
    AudioParam.prototype.setValueAtTime = function (value, time) {
      if ([150, 580, 310].includes(value)) window.pondCuePitches.push(value);
      return start.call(this, value, time);
    };
  });
  await page.goto('/');
  await ready(page);
  await page.getByRole('button', { name: 'Sound', exact: true }).click();
  await openTray(page);
  await page.getByRole('button', { name: 'Make a row' }).click();
  for (const name of ['frog', 'stone', 'lily pad']) await page.getByRole('button', { name: 'Add ' + name }).click();
  const play = page.getByRole('button', { name: 'Play your row' });
  await play.click();
  await expect.poll(() => page.evaluate(() => window.pondCuePitches.slice())).toEqual([150, 310, 580]);
  await expect(play).toHaveAttribute('aria-pressed', 'false');

  await page.getByRole('button', { name: 'Sound', exact: true }).click();
  await play.click();
  await expect(page.locator('[data-playing]')).toHaveAttribute('data-kind', 'frog');
  await expect(page.locator('[data-playing]')).toHaveAttribute('data-kind', 'stone');
  await play.click();
  await expect(page.locator('[data-playing]')).toHaveCount(0);
  expect(await page.evaluate(() => window.pondCuePitches)).toEqual([150, 310, 580]);
});

test('the optional tray stays available after an offline reload', async ({ page, context }) => {
  await page.goto('/');
  await expect(page.locator('#scene')).toHaveAttribute('data-offline-ready', 'true', { timeout: 10_000 });
  await context.setOffline(true);
  await page.reload();
  await ready(page);
  await openTray(page);
  await page.getByRole('button', { name: 'Make a row' }).click();
  await page.getByRole('button', { name: 'Add frog' }).click();
  await expect(page.getByRole('list', { name: 'Your row' }).locator('[data-kind]')).toHaveCount(1);
});
