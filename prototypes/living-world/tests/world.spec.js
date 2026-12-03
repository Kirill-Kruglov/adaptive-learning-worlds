import { readFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { expect, test } from '@playwright/test';
import { saveKey } from '../src/world/save.js';

const entry = '#world-app[data-ready="true"]';

async function load(page) {
  await page.goto('/');
  await expect(page.locator(entry)).toBeVisible();
}

function pin(page, id) {
  return page.locator(`.map-pin[data-object="${id}"]`);
}

function place(page, label) {
  return page.getByRole('navigation', { name: 'Places' }).getByRole('button', { name: label, exact: true });
}

const save = (page) => page.evaluate((key) => JSON.parse(localStorage.getItem(key)), saveKey);

test('world trail, comparison and workshop persist and replay independently', async ({ page }) => {
  const errors = [];
  page.on('pageerror', (error) => errors.push(error.message));
  await load(page);
  if (process.env.POND_WORLD_EXPECT_PACK) {
    await expect(page.locator('#world-app')).toHaveAttribute('data-presentation', process.env.POND_WORLD_EXPECT_PACK);
  }
  await place(page, 'Garden').click();
  await pin(page, 'garden.berries').click();
  await expect(page.getByRole('button', { name: 'Berries, in satchel' })).toBeVisible();
  await pin(page, 'garden.token.leaf').click();
  await pin(page, 'garden.token.wave').click();
  await place(page, 'Bird grove').click();
  await pin(page, 'grove.nest').click();
  await expect(page.getByRole('status')).toContainText('Two blue rings');
  await pin(page, 'grove.nest').click();
  await expect(page.getByRole('status')).toContainText('One golden ring');
  await pin(page, 'grove.nest').click();
  await expect(page.getByRole('button', { name: 'Berries, in satchel' })).toBeVisible();
  await place(page, 'Garden').click();
  await pin(page, 'garden.basket').click();

  await place(page, 'Pond').click();
  await pin(page, 'pond.research').click();
  const research = page.getByRole('dialog', { name: 'Ripple investigation' });
  await research.getByRole('button', { name: 'Touches' }).click();
  await research.getByRole('button', { name: 'Make a ripple' }).click();
  await expect(research.locator('#trial-note')).toContainText('touched');
  await research.getByRole('button', { name: 'Further' }).click();
  await expect(research.getByRole('button', { name: 'Small' })).toBeDisabled();
  await research.getByRole('button', { name: 'Make a ripple' }).click();
  await expect(research.locator('#trial-note')).toContainText('stopped short');
  await expect(research.getByRole('listitem')).toHaveCount(2);
  const beforeClose = await save(page);
  await page.keyboard.press('Escape');
  await expect(research).toBeHidden();
  await expect(pin(page, 'pond.research')).toBeFocused();
  expect((await save(page)).camera).toEqual(beforeClose.camera);

  await place(page, 'Workshop').click();
  await pin(page, 'workshop.circuit').click();
  const workshop = page.getByRole('dialog', { name: 'Lantern bench' });
  await workshop.getByRole('button', { name: 'Second bridge' }).click();
  await workshop.getByRole('button', { name: 'Switch' }).click();
  await expect(workshop.locator('#lamp-status')).toContainText('dark');
  await workshop.getByRole('button', { name: 'First bridge' }).click();
  await expect(workshop.locator('#lamp-status')).toContainText('lit');
  await workshop.getByRole('button', { name: 'Back to map' }).click();
  await page.locator('.settings summary').click();
  await page.getByLabel('Label map controls').check();

  const beforeReload = await save(page);
  await load(page);
  expect((await save(page)).camera).toEqual(beforeReload.camera);
  await expect(page.locator('.map-tools [data-camera="in"] span')).toBeVisible();
  await expect(page.getByRole('button', { name: 'Berries, used' })).toBeVisible();
  await pin(page, 'workshop.circuit').click();
  await expect(workshop.locator('#lamp-status')).toContainText('lit');
  await workshop.getByRole('button', { name: 'Back to map' }).click();
  await page.locator('#explore summary').click();
  await page.getByRole('button', { name: 'Replay the trail' }).click();
  const replayed = await save(page);
  expect(replayed.trail).toEqual({ berry: 'source', leaf: 'source', wave: 'source' });
  expect(replayed.trailRun).toBe(2);
  expect(replayed.circuit).toEqual(beforeReload.circuit);
  expect(replayed.research).toEqual(beforeReload.research);
  expect(errors).toEqual([]);
});

test('emulated touch changes the camera without misfiring a tap and can swipe back', async ({ browser }, testInfo) => {
  const context = await browser.newContext({
    viewport: { width: 430, height: 830 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true,
    baseURL: process.env.POND_WORLD_TOUCH_URL ?? testInfo.project.use.baseURL,
  });
  const page = await context.newPage();
  try {
    await load(page);
    await place(page, 'Garden').tap();
    const cdp = await context.newCDPSession(page);
    const point = (id, x, y) => ({ id, x, y });
    const touch = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
    const start = await save(page);
    await touch('touchStart', [point(1, 155, 450), point(2, 245, 455)]);
    await touch('touchMove', [point(1, 108, 426), point(2, 310, 475)]);
    await touch('touchEnd', []);
    await expect.poll(async () => (await save(page)).camera.zoom).toBeGreaterThan(start.camera.zoom);
    const beforeDrag = await save(page);
    await touch('touchStart', [point(1, 155, 488)]);
    await touch('touchMove', [point(1, 229, 521)]);
    await touch('touchEnd', []);
    await expect.poll(async () => (await save(page)).camera.x).not.toBe(beforeDrag.camera.x);
    expect((await save(page)).trail).toEqual(start.trail);

    await place(page, 'Pond').tap();
    await pin(page, 'pond.research').tap();
    const grab = await page.locator('#activity-grab').boundingBox();
    await touch('touchStart', [point(1, grab.x + 33, grab.y + 32)]);
    await touch('touchMove', [point(1, grab.x + 37, grab.y + 106)]);
    await touch('touchEnd', []);
    await expect(page.getByRole('dialog')).toBeHidden();
  } finally {
    await context.close();
  }
});

test('keyboard navigation and invalid persisted data have usable alternatives', async ({ page }) => {
  await page.addInitScript((key) => {
    localStorage.setItem(key, '{"version":5}');
  }, saveKey);
  await load(page);
  await page.locator('#map').focus();
  const left = await pin(page, 'pond.research').evaluate((el) => el.style.left);
  await page.keyboard.press('ArrowRight');
  expect(await pin(page, 'pond.research').evaluate((el) => el.style.left)).not.toBe(left);
  await page.locator('.settings summary').click();
  await expect(page.locator('#storage-note')).toContainText('stays temporary');
  await page.getByLabel('Reduce motion').check();
  await page.locator('.settings summary').click();
  await page.locator('#explore summary').focus();
  await page.keyboard.press('Enter');
  const accessibleResearch = page.locator('.explore-panel').getByRole('button', { name: 'Look closer' });
  await accessibleResearch.focus();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('dialog', { name: 'Ripple investigation' })).toBeVisible();
  expect(await page.evaluate((key) => localStorage.getItem(key), saveKey)).toBe('{"version":5}');
});

test('an unavailable art pack leaves the world playable', async ({ browser }, testInfo) => {
  test.skip(!process.env.POND_WORLD_EXPECT_PACK, 'Requires a staged local art pack.');
  const context = await browser.newContext({ serviceWorkers: 'block', baseURL: testInfo.project.use.baseURL });
  try {
    await context.route('**/world-pack/manifest.json', (route) => route.abort());
    const page = await context.newPage();
    await load(page);
    await expect(page.locator('#world-app')).toHaveAttribute('data-presentation', 'placeholder');
    await place(page, 'Garden').click();
    await pin(page, 'garden.berries').click();
    await expect(page.getByRole('button', { name: 'Berries, in satchel' })).toBeVisible();
  } finally {
    await context.close();
  }
});

test('loopback reload uses the cached build after its disposable listener closes', async ({ page }) => {
  const mime = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', webp: 'image/webp' };
  const server = createServer(async (request, response) => {
    const path = new URL(request.url, 'http://127.0.0.1').pathname.replace(/^\/$/, '/index.html');
    if (!/^\/(?:assets\/|world-pack\/)?[\w-]+\.(html|js|css|json|webp)$/.test(path)) {
      response.writeHead(404).end();
      return;
    }
    try {
      const file = new URL(`../.world-review/site${path}`, import.meta.url);
      const contents = await readFile(file);
      response.writeHead(200, { 'Content-Type': mime[path.split('.').at(-1)] }).end(contents);
    } catch {
      response.writeHead(404).end();
    }
  });
  await new Promise((resolve, reject) => server.listen(0, '127.0.0.1', resolve).once('error', reject));
  const url = `http://127.0.0.1:${server.address().port}/`;
  function close() {
    const ended = new Promise((resolve) => server.close(resolve));
    server.closeAllConnections();
    return ended;
  }
  try {
    await page.goto(url);
    await expect(page.locator(entry)).toBeVisible();
    await page.waitForFunction(() => navigator.serviceWorker.controller !== null);
    const pack = await page.locator(entry).getAttribute('data-presentation');
    await close();
    await page.reload();
    await expect(page.locator(entry)).toHaveAttribute('data-presentation', pack);
    await place(page, 'Pond').click();
    await pin(page, 'pond.research').click();
    await expect(page.getByRole('dialog', { name: 'Ripple investigation' })).toBeVisible();
  } finally {
    if (server.listening) await close();
  }
});
