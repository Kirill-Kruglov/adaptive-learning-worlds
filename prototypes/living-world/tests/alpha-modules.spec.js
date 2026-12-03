import { expect, test } from '@playwright/test';
import { exportFixture } from './browser-helpers.js';

async function openTray(page) {
  await page.goto('/');
  await expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true');
  await expect(page.locator('#activities')).toBeHidden();
  await page.getByRole('button', { name: 'Pond play', exact: true }).click();
}

test('frog model time is keyboard operable and prediction remains separate from the reveal', async ({ page }) => {
  await openTray(page);
  await page.getByRole('button', { name: 'Frog life cycle', exact: true }).press('Enter');
  const slider = page.getByRole('slider', { name: 'Model time' });
  await expect(slider).toHaveAttribute('aria-valuetext', 'Eggs');
  await slider.press('ArrowRight');
  await expect(slider).toHaveAttribute('aria-valuetext', 'Tadpole');
  await expect(page.getByText('Model steps skip real time.')).toBeVisible();
  const options = page.getByRole('group', { name: 'Next-stage picture choices' });
  await options.getByRole('button', { name: 'Eggs' }).press('Enter');
  await expect(page.getByText('Next in the model', { exact: false })).toHaveCount(0);
  await options.getByRole('button', { name: 'Show next stage' }).press('Enter');
  await expect(page.getByText('Chosen picture · Eggs')).toBeVisible();
  await expect(page.getByText('Next in the model · Froglet')).toBeVisible();
  await slider.press('End');
  await expect(slider).toHaveAttribute('aria-valuetext', 'Adult frog');
  await expect(options).toHaveCount(0);
});

test('touch can compare stages and reconstruct a life-cycle sequence in reduced motion', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true,
    reducedMotion: 'reduce' });
  try {
    const page = await context.newPage();
    await page.goto('/');
    await page.getByRole('button', { name: 'Pond play', exact: true }).tap();
    await page.getByRole('button', { name: 'Frog life cycle' }).tap();
    await page.getByRole('button', { name: 'Compare stages' }).tap();
    await page.getByRole('group', { name: 'Choose the second stage' }).getByRole('button', { name: 'Adult frog' }).tap();
    await expect(page.locator('.life-compare [data-stage="adult_frog"]')).toBeVisible();
    await page.getByRole('button', { name: 'Build the order' }).tap();
    const choices = page.getByRole('group', { name: 'Life-cycle sequence pictures' });
    await choices.getByRole('button', { name: 'Froglet' }).tap();
    await choices.getByRole('button', { name: 'Eggs' }).tap();
    const row = page.getByRole('list', { name: 'Your life-cycle sequence' });
    await expect(row.locator('[data-life-piece]')).toHaveCount(2);
    await choices.getByRole('button', { name: 'Show usual order' }).tap();
    await expect(page.getByRole('list', { name: 'Usual order' }).locator('[data-life-piece]')).toHaveCount(4);
    await expect(row.locator('[data-life-piece]').first()).toHaveAttribute('data-life-piece', 'froglet');
    await page.getByRole('button', { name: 'Caregiver' }).tap();
    await expect(page.locator('[data-offline]')).toHaveText(/leave animals and eggs undisturbed/);
  } finally { await context.close(); }
});

test('the route board accepts keyboard navigation and two solutions without recording judgments', async ({ page }) => {
  await openTray(page);
  await page.getByRole('button', { name: 'Build a route' }).press('Enter');
  const cell = (index) => page.locator('[data-key="route-cell-' + index + '"]');
  await cell(0).press('Enter');
  await cell(0).press('ArrowRight');
  await expect(cell(1)).toBeFocused();
  await cell(1).press('ArrowRight');
  await expect(cell(2)).toBeFocused();
  await cell(2).press('Enter');
  await cell(4).press('Enter');
  await page.getByRole('button', { name: 'Try route' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'reached the landing' })).toBeVisible();
  await expect(page.getByRole('img', { name: 'Travelled up 1, right 2, right 2, down 2' })).toBeVisible();
  await page.getByRole('button', { name: 'Near hop' }).click();
  await page.getByRole('button', { name: 'Try route' }).click();
  await expect(page.getByRole('status').filter({ hasText: 'beyond this game hop' })).toBeVisible();
  await page.getByRole('button', { name: 'Clear route' }).click();
  await page.getByRole('button', { name: 'Far hop' }).click();
  for (const index of [15, 17, 19]) await cell(index).click();
  await page.getByRole('button', { name: 'Try route' }).click();
  await expect(page.getByRole('img', { name: 'Travelled down 2, right 2, right 2, up 1' })).toBeVisible();
  expect((await exportFixture(page)).observations).toEqual([]);
});

test('water research accepts an optional picture prediction, one change and an identical repeat', async ({ page }) => {
  await openTray(page);
  await page.getByRole('button', { name: 'Try an experiment' }).click();
  const lab = page.getByRole('region', { name: 'Water experiment' });
  const distance = lab.getByRole('group', { name: 'Experiment distance' });
  await distance.getByRole('button', { name: 'Far', exact: true }).click();
  await lab.getByRole('button', { name: 'Stops short of the leaf' }).click();
  await expect(lab.locator('[data-outcome]')).toHaveCount(0);
  await lab.getByRole('button', { name: 'Run experiment' }).click();
  await expect(lab.locator('[data-outcome="reach"]')).toHaveCount(1);
  await expect(lab.getByText('Chosen picture · Stops short of the leaf')).toBeVisible();
  await lab.getByRole('button', { name: 'Short spread' }).click();
  await expect(distance.getByRole('button', { name: 'Near', exact: true })).toBeDisabled();
  await lab.getByRole('button', { name: 'Run experiment' }).click();
  await expect(lab.locator('[data-outcome]')).toHaveCount(2);
  await expect(lab.locator('[data-outcome="miss"]')).toHaveCount(1);
  await lab.getByRole('button', { name: 'Repeat setup' }).click();
  await lab.getByRole('button', { name: 'Run experiment' }).click();
  await expect(lab.locator('[data-outcome="miss"]')).toHaveCount(2);
  expect((await exportFixture(page)).observations).toEqual([]);
});

test('a tap builds and tests a short route on a narrow screen', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  try {
    const page = await context.newPage();
    await page.goto('/');
    await page.getByRole('button', { name: 'Pond play', exact: true }).tap();
    await page.getByRole('button', { name: 'Build a route' }).tap();
    for (const index of [6, 8]) await page.locator('[data-key="route-cell-' + index + '"]').tap();
    await page.getByRole('button', { name: 'Try route' }).tap();
    await expect(page.getByRole('status').filter({ hasText: 'stops at the reeds' })).toBeVisible();
    await page.getByRole('button', { name: 'Back to pond' }).tap();
    await expect(page.locator('#activities')).toBeHidden();
  } finally { await context.close(); }
});
