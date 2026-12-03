import { expect, test } from '@playwright/test';
import { center, exportFixture } from './browser-helpers.js';

const ready = (page, timeout = 5000) => expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true', { timeout });

async function warmCache(page, path = '/') {
  await page.goto(path);
  await expect(page.locator('#scene')).toHaveAttribute('data-offline-ready', 'true', { timeout: 10_000 });
}

for (const viewport of [{ width: 1024, height: 600 }, { width: 1280, height: 720 }]) {
  test(`D1: landscape ${viewport.width}×${viewport.height} fits the pond and controls`, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, viewport, isMobile: true, hasTouch: true });
    try {
      const page = await context.newPage();
      await page.goto('/');
      await ready(page);
      const bounds = await page.locator('#scene, #light, #sound, #motion').evaluateAll((elements) => ({
        bottoms: elements.map((element) => element.getBoundingClientRect().bottom),
        viewportHeight: window.innerHeight,
      }));
      expect(bounds.viewportHeight).toBe(viewport.height);
      expect(Math.max(...bounds.bottoms)).toBeLessThanOrEqual(viewport.height);
    } finally {
      await context.close();
    }
  });
}

for (const interruption of ['blur', 'pagehide', 'visibilitychange']) {
  test(`D2: ${interruption} cancels a drag even without pointer termination`, async ({ browser, baseURL }) => {
    const context = await browser.newContext({ baseURL, viewport: { width: 844, height: 390 }, hasTouch: true });
    try {
      const page = await context.newPage();
      await page.goto('/');
      await ready(page);
      const leaf = page.locator('#leaf-target');
      const start = center(await leaf.boundingBox());
      const point = async () => center(await leaf.boundingBox()).x;
      const cdp = await context.newCDPSession(page);
      const touch = (type, point) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints: point ? [point] : [] });
      await touch('touchStart', start);
      await touch('touchMove', { x: start.x + 70, y: start.y });
      await expect.poll(point).toBeGreaterThan(start.x + 55);
      await page.evaluate((type) => {
        // Deliver the lifecycle signal without letting Chromium synthesize pointercancel first.
        if (type === 'visibilitychange') {
          Object.defineProperty(document, 'visibilityState', { value: 'hidden', configurable: true });
          document.dispatchEvent(new Event(type));
          Reflect.deleteProperty(document, 'visibilityState');
        } else {
          window.dispatchEvent(new Event(type));
        }
      }, interruption);
      await expect.poll(point).toBeCloseTo(start.x, 0);
      await expect(leaf).not.toHaveClass(/dragging/);
      await page.locator('#frog-target').press('Enter');
      await leaf.press('ArrowRight');
      await touch('touchEnd');
      expect((await exportFixture(page)).observations.map((event) => event.object_id)).toEqual(['frog', 'leaf']);
    } finally {
      await context.close();
    }
  });
}

async function withStalledRequests(context, matches, check) {
  let release;
  const gate = new Promise((resolve) => { release = resolve; });
  let hits = 0;
  await context.route(matches, async (route) => {
    hits += 1;
    await gate;
    await route.abort();
  });
  try {
    await check(() => hits);
  } finally {
    release();
    await context.unrouteAll({ behavior: 'wait' });
  }
}

test('D3: a cached build opens with the asset network stalled', async ({ page, context }) => {
  await warmCache(page);
  await withStalledRequests(context, '**/assets/**', async (hits) => {
    await page.reload({ waitUntil: 'commit', timeout: 5000 });
    await ready(page, 3500);
    expect(hits()).toBe(0);
  });
});

test('D3: a cached shell opens after the HTML network timeout', async ({ page, context, baseURL }) => {
  await warmCache(page);
  await withStalledRequests(context, (url) => url.origin === baseURL && url.pathname === '/', async (hits) => {
    await page.reload({ waitUntil: 'commit', timeout: 5000 });
    await ready(page);
    expect(hits()).toBeGreaterThan(0);
  });
});

test('D4: the caregiver prompt reflects reduced motion and changes with the setting', async ({ page }) => {
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await ready(page);
  await page.getByRole('button', { name: 'Make a ripple in the water' }).press('Enter');
  await page.getByRole('button', { name: 'Caregiver' }).click();
  const prompt = page.getByRole('heading', { name: 'Water model' }).locator('..').locator('p');
  await expect(prompt).toHaveText(/ring marks where/i);
  await expect(prompt).not.toHaveText(/watch the rings spread outward/i);
  await page.locator('#motion').click();
  await expect(prompt).toHaveText(/spread outward/i);
});

test('D5: visible labels match accessible names in both toggle states', async ({ page }) => {
  await page.goto('/');
  await ready(page);
  for (const id of ['light', 'sound', 'motion']) {
    const toggle = page.locator(`#${id}`);
    const text = (await toggle.innerText()).trim();
    await expect(toggle).toHaveAccessibleName(text);
    await toggle.click();
    await expect(toggle).toHaveAccessibleName(text);
    await expect(toggle).toHaveText(text);
  }
});

test('D6: keyboard and non-pointer activations never impersonate a measured touch', async ({ page }) => {
  await page.goto('/');
  await ready(page);
  const water = page.locator('#water-target');
  await water.press('Enter');
  await water.evaluate((button) => button.click());
  await water.click({ position: { x: 70, y: 56 } });
  await page.locator('#leaf-target').press('ArrowRight');
  const { observations } = await exportFixture(page);
  expect(observations.map((event) => event.object_id)).toEqual(['water', 'water', 'water', 'leaf']);
  expect(observations[0].payload).toEqual({ input: 'non_pointer' });
  expect(observations[1].payload).toEqual({ input: 'non_pointer' });
  expect(observations[2].payload).toEqual({ x: expect.any(Number), y: expect.any(Number) });
  expect(observations[3].payload).toMatchObject({
    input: 'keyboard', from: { x: 312, y: 406 }, to: { x: 344, y: 406 },
  });
});

test('D7: cached Pixi opens from either entry path and does not enable unseen Phaser', async ({ page, context }) => {
  await warmCache(page);
  await context.setOffline(true);
  for (const path of ['/?engine=pixi', '/index.html', '/index.html?engine=pixi']) {
    await page.goto(path);
    await ready(page);
    await expect(page.locator('#scene')).toHaveAttribute('data-engine', 'pixi');
  }
  await expect(page.goto('/?engine=phaser')).rejects.toThrow(/net::ERR/);
  await context.setOffline(false);
  await warmCache(page, '/?engine=phaser');
  await context.setOffline(true);
  await page.goto('/index.html?engine=phaser');
  await ready(page);
  await expect(page.locator('#scene')).toHaveAttribute('data-engine', 'phaser');
});
