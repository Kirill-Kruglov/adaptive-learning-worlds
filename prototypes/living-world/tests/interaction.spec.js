import { readFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

async function open(page, engine) {
  await page.goto(`/?engine=${engine}`);
  await expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true');
}

async function exportFixture(page) {
  await page.getByRole('button', { name: 'Caregiver' }).click();
  await expect(page.getByRole('heading', { name: 'Water model' })).toBeVisible();
  await expect(page.getByRole('heading', { name: 'Make-believe' })).toBeVisible();
  const download = page.waitForEvent('download');
  await page.getByRole('button', { name: 'Export local JSON' }).click();
  return JSON.parse(await readFile(await (await download).path(), 'utf8'));
}

const center = (box) => ({ x: box.x + box.width / 2, y: box.y + box.height / 2 });

for (const engine of ['pixi', 'phaser']) {
  test(`${engine}: mouse and keyboard work, with local-only requests and observations`, async ({ page }) => {
    const failed = [];
    const external = [];
    page.on('pageerror', (error) => failed.push(error.message));
    page.on('request', (request) => {
      if (/^https?:/.test(request.url()) && new URL(request.url()).hostname !== '127.0.0.1') external.push(request.url());
    });
    await open(page, engine);
    await expect(page.getByRole('button', { name: 'Caregiver' })).toHaveAttribute('aria-expanded', 'false');
    await page.getByRole('button', { name: 'Tap the frog' }).click();
    const water = page.getByRole('button', { name: 'Make a ripple in the water' });
    await water.click({ position: { x: 70, y: 56 } });
    const leaf = page.getByRole('button', { name: 'Move the golden leaf' });
    const begin = center(await leaf.boundingBox());
    await page.mouse.move(begin.x, begin.y);
    await page.mouse.down();
    await page.mouse.move(begin.x + 100, begin.y + 28, { steps: 6 });
    await page.mouse.up();
    await expect.poll(async () => center(await leaf.boundingBox()).x).toBeGreaterThan(begin.x + 90);
    await leaf.press('ArrowRight');
    await page.getByRole('button', { name: 'Night' }).click();
    await expect(page.getByRole('button', { name: 'Night' })).toHaveAttribute('aria-pressed', 'true');
    await expect(page.getByRole('button', { name: 'Sound' })).toHaveAttribute('aria-pressed', 'false');
    await page.getByRole('button', { name: 'Sound' }).click();
    await expect(page.getByRole('button', { name: 'Sound' })).toHaveAttribute('aria-pressed', 'true');
    const { schema_version, observations } = await exportFixture(page);
    assertObservations(schema_version, observations, ['frog', 'water', 'leaf', 'leaf', 'light', 'sound']);
    expect(observations[2].payload.to.x).toBeGreaterThan(observations[2].payload.from.x);
    expect(failed).toEqual([]);
    expect(external).toEqual([]);
  });

  test(`${engine}: emulated touch supports tapping, drag, cancellation and reduced motion`, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, viewport: { width: 844, height: 390 }, isMobile: true, hasTouch: true, reducedMotion: 'reduce' });
    try {
      const page = await context.newPage();
      await open(page, engine);
      const cdp = await context.newCDPSession(page);
      const touch = (type, point) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: point ? [point] : [] });
      const tapAt = async (point) => {
        await touch('touchStart', point);
        await touch('touchEnd');
      };
      await expect(page.getByRole('button', { name: 'Reduced motion' })).toHaveAttribute('aria-pressed', 'true');
      expect((await page.getByRole('button', { name: 'Night' }).boundingBox()).y + 48).toBeLessThanOrEqual(390);
      await tapAt(center(await page.getByRole('button', { name: 'Tap the frog' }).boundingBox()));
      const water = await page.getByRole('button', { name: 'Make a ripple in the water' }).boundingBox();
      await tapAt({ x: water.x + 58, y: water.y + 34 });
      const leaf = page.getByRole('button', { name: 'Move the golden leaf' });
      const box = await leaf.boundingBox();
      expect(box.width).toBeGreaterThanOrEqual(48);
      expect(box.height).toBeGreaterThanOrEqual(48);
      const start = center(box);
      await touch('touchStart', start);
      await touch('touchMove', { x: start.x + 75, y: start.y + 12 });
      await touch('touchCancel');
      await expect.poll(async () => center(await leaf.boundingBox()).x).toBeCloseTo(start.x, 0);
      await touch('touchStart', start);
      await touch('touchMove', { x: start.x + 74, y: start.y + 10 });
      await touch('touchEnd');
      await expect.poll(async () => center(await leaf.boundingBox()).x).toBeGreaterThan(start.x + 60);
      await tapAt(center(await page.getByRole('button', { name: 'Night' }).boundingBox()));
      await expect(page.getByRole('button', { name: 'Night' })).toHaveAttribute('aria-pressed', 'true');
      const { schema_version, observations } = await exportFixture(page);
      assertObservations(schema_version, observations, ['frog', 'water', 'leaf', 'light']);
    } finally {
      await context.close();
    }
  });

  test(`${engine}: production page reloads after caching with the network offline`, async ({ page, context }) => {
    await open(page, engine);
    await expect(page.locator('#scene')).toHaveAttribute('data-offline-ready', 'true');
    await context.setOffline(true);
    await page.reload({ waitUntil: 'domcontentloaded' });
    await expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true');
    await page.getByRole('button', { name: 'Tap the frog' }).click();
    const { schema_version, observations } = await exportFixture(page);
    assertObservations(schema_version, observations, ['frog']);
  });
}

function assertObservations(version, observations, objects) {
  expect(version).toBe(1);
  expect(observations.map((event) => event.object_id)).toEqual(objects);
  for (const [index, event] of observations.entries()) {
    expect(event).toMatchObject({
      experience_id: 'living-world.pond', experience_version: '0.1.0',
      sequence: index + 1, schema_version: 1, assistance: 'unknown',
    });
    expect(event.session_id).toMatch(/^local-[a-f0-9]{24}$/);
    expect(event.event_id).toBe(`${event.session_id}:${index + 1}`);
    expect(Object.keys(event).sort()).toEqual([
      'action', 'assistance', 'event_id', 'experience_id', 'experience_version', 'object_id',
      'payload', 'schema_version', 'sequence', 'session_id',
    ]);
  }
}
