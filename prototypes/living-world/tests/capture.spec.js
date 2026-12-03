import { mkdir } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

test('capture desktop day and emulated landscape night scenes', async ({ page, browser, baseURL }) => {
  await mkdir('evidence', { recursive: true });
  await page.goto('/');
  await expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true');
  // Clicking the target drives the same jump and ripple used in play.
  await page.getByRole('button', { name: 'Tap the frog' }).click();
  await page.evaluate(() => new Promise((resolve) => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await page.screenshot({ path: 'evidence/pond-day.png', fullPage: true });

  const context = await browser.newContext({
    baseURL, viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true,
  });
  try {
    const touch = await context.newPage();
    await touch.goto('/?engine=phaser');
    await expect(touch.locator('#scene')).toHaveAttribute('data-ready', 'true');
    await touch.getByRole('button', { name: 'Night' }).tap();
    await expect(touch.getByRole('button', { name: 'Night' })).toHaveAttribute('aria-pressed', 'true');
    await touch.screenshot({ path: 'evidence/pond-night-touch.png', fullPage: true });
  } finally {
    await context.close();
  }
});
