import { expect, test } from '@playwright/test';

const saveKey = 'alw.willow-pond.save';
async function jump(page, place) {
  await page.getByText('Places', { exact: true }).click();
  await page.getByRole('button', { name: place, exact: true }).click();
}
const view = (page) => page.locator('#viewport');
const saved = (page) => page.evaluate((key) => JSON.parse(localStorage.getItem(key)), saveKey);
const points = async (locator) => {
  const box = await locator.boundingBox();
  return { x: Math.round(box.x + box.width / 2), y: Math.round(box.y + box.height / 2) };
};

test('touch collect, carry, match, reload and replay the nest across places', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  try {
    const page = await context.newPage();
    await page.goto('/');
    await expect(page.getByRole('heading', { name: 'Willow Pond' })).toBeVisible();
    const leaves = page.getByRole('button', { name: 'Collect leaf paper token' });
    const waves = page.getByRole('button', { name: 'Collect wave paper token' });
    await leaves.first().tap();
    await leaves.first().tap();
    await waves.first().tap();
    await waves.first().tap();
    await expect(page.locator('#basket-count')).toHaveText('4');
    await jump(page, 'Bird grove');
    await page.getByRole('button', { name: 'Visit the bird nest' }).tap();
    const activity = page.getByRole('region', { name: 'The bird nest' });
    await expect(activity).toBeVisible();
    for (const mark of ['leaf', 'wave']) {
      for (const order of ['first', 'second']) {
        const tokenName = mark[0].toUpperCase() + mark.slice(1) + ' token';
        await page.getByRole('button', { name: tokenName, exact: true }).first().tap();
        await activity.getByRole('button', { name: 'Place token in ' + order + ' ' + mark + ' space' }).tap();
      }
    }
    await expect(activity.locator('[data-nest-ready]')).toHaveAttribute('data-nest-ready', 'true');
    await expect(page.locator('#basket-count')).toHaveText('0');
    await page.getByRole('button', { name: 'Back to world' }).tap();
    await expect(view(page)).toHaveAttribute('data-nest-ready', 'true');
    await expect(page.getByRole('button', { name: /Basket/ })).toHaveAttribute('aria-expanded', 'false');
    await page.reload();
    await expect(view(page)).toHaveAttribute('data-nest-ready', 'true');
    await page.getByRole('button', { name: 'Visit the bird nest' }).tap();
    await page.getByRole('button', { name: 'Replay nest' }).tap();
    await expect(activity.locator('[data-nest-ready]')).toHaveAttribute('data-nest-ready', 'false');
    expect((await saved(page)).world.bird.instance).toBe(2);
    await page.getByRole('button', { name: 'Visit garden' }).tap();
    await expect(leaves).toHaveCount(2);
    await expect(waves).toHaveCount(2);
  } finally { await context.close(); }
});

test('an object drag commits on release, and window blur rolls back the draft', async ({ page }) => {
  await page.goto('/');
  await jump(page, 'Pond');
  const original = await saved(page);
  const leaf = page.getByRole('button', { name: 'Move floating leaf' });
  const start = await points(leaf);
  await page.mouse.move(start.x, start.y);
  await page.mouse.down();
  await page.mouse.move(start.x + 35, start.y, { steps: 5 });
  expect((await saved(page)).world.leaf).toEqual(original.world.leaf);
  await page.mouse.up();
  const moved = await saved(page);
  expect(moved.world.leaf.x).toBeGreaterThan(original.world.leaf.x);
  expect(moved.camera).toEqual(original.camera);
  const next = await points(leaf);
  await page.mouse.move(next.x, next.y);
  await page.mouse.down();
  await page.mouse.move(next.x + 35, next.y, { steps: 5 });
  await page.evaluate(() => window.dispatchEvent(new Event('blur')));
  await page.mouse.up();
  expect((await saved(page)).world.leaf).toEqual(moved.world.leaf);
});

test('dragging on a token pans, and a two-finger map pinch cancels a pending leaf drag', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  try {
    const page = await context.newPage();
    await page.goto('/');
    const cdp = await context.newCDPSession(page);
    const touch = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
    const camera = (key) => view(page).getAttribute(key);
    const item = await points(page.getByRole('button', { name: 'Collect leaf paper token' }).first());
    const priorX = await camera('data-camera-x');
    await touch('touchStart', [{ id: 1, ...item }]);
    await touch('touchMove', [{ id: 1, x: item.x - 62, y: item.y }]);
    await touch('touchEnd', []);
    await expect.poll(() => camera('data-camera-x')).not.toBe(priorX);
    await expect(page.locator('#basket-count')).toHaveText('0');

    await jump(page, 'Pond');
    const original = (await saved(page)).world.leaf;
    const zoom = Number(await camera('data-camera-zoom'));
    const leaf = await points(page.getByRole('button', { name: 'Move floating leaf' }));
    const first = { id: 1, x: leaf.x - 20, y: leaf.y };
    const second = { id: 2, x: leaf.x + 54, y: leaf.y };
    await touch('touchStart', [{ id: 1, ...leaf }]);
    await touch('touchMove', [first]);
    await touch('touchStart', [first, second]);
    await touch('touchMove', [{ ...first, x: first.x - 14 }, { ...second, x: second.x + 48 }]);
    await touch('touchEnd', []);
    await expect.poll(async () => Number(await camera('data-camera-zoom'))).toBeGreaterThan(zoom);
    expect((await saved(page)).world.leaf).toEqual(original);
  } finally { await context.close(); }
});

test('inventory dragging uses one token without panning and the button returns to the same view', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Collect leaf paper token' }).first().press('Enter');
  await jump(page, 'Bird grove');
  const before = (await saved(page)).camera;
  await page.getByRole('button', { name: 'Visit the bird nest' }).press('Enter');
  const token = await points(page.getByRole('button', { name: 'Leaf token', exact: true }));
  const target = await points(page.getByRole('button', { name: 'Place token in first leaf space' }));
  await page.mouse.move(token.x, token.y);
  await page.mouse.down();
  await page.mouse.move(target.x, target.y, { steps: 10 });
  await page.mouse.up();
  await expect(page.getByRole('button', { name: 'Take leaf token from first leaf space' })).toBeVisible();
  await expect(page.locator('#basket-count')).toHaveText('0');
  await page.getByRole('button', { name: 'Back to world' }).press('Enter');
  expect((await saved(page)).camera).toEqual(before);
});

test('two-finger activity return respects the setting and back remains available', async ({ browser, baseURL }) => {
  const context = await browser.newContext({ baseURL, viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });
  try {
    const page = await context.newPage();
    await page.goto('/');
    await jump(page, 'Bird grove');
    const go = () => page.getByRole('button', { name: 'Visit the bird nest' }).tap();
    const branch = page.locator('.branch-art');
    const session = await context.newCDPSession(page);
    async function swipe() {
      const box = await branch.boundingBox();
      const y = Math.round(box.y + box.height / 2);
      const first = { id: 1, x: Math.round(box.x + 36), y };
      const second = { id: 2, x: Math.round(box.x + 94), y };
      const send = (type, touchPoints) => session.send('Input.dispatchTouchEvent', { type, touchPoints });
      await send('touchStart', [first, second]);
      await send('touchMove', [{ ...first, x: first.x + 102 }, { ...second, x: second.x + 102 }]);
      await send('touchEnd', []);
    }
    await go();
    await swipe();
    await expect(view(page)).toBeVisible();
    await page.getByRole('button', { name: 'Controls', exact: true }).tap();
    await page.getByLabel('Two-finger swipe right to return').uncheck();
    await page.getByRole('button', { name: 'Close controls' }).tap();
    await go();
    await swipe();
    await expect(page.locator('#activity')).toBeVisible();
    await page.getByRole('button', { name: 'Back to world' }).tap();
    await expect(view(page)).toBeVisible();
  } finally { await context.close(); }
});

test('spatial workshop and pond update locally, with keyboard and reduced-motion settings', async ({ page, context }) => {
  const hits = [];
  context.on('request', (request) => hits.push(request.url()));
  await page.emulateMedia({ reducedMotion: 'reduce' });
  await page.goto('/');
  await expect(page.locator('html')).toHaveAttribute('data-reduced', 'true');
  await jump(page, 'Pond');
  const leaf = page.getByRole('button', { name: 'Move floating leaf' });
  const prior = (await saved(page)).world.leaf;
  await leaf.press('ArrowRight');
  expect((await saved(page)).world.leaf.x).toBeGreaterThan(prior.x);
  await page.getByRole('button', { name: 'Look in the pond' }).press('Enter');
  await page.getByRole('button', { name: 'Far', exact: true }).press('Enter');
  await page.getByRole('button', { name: 'Reaches the leaf' }).press('Enter');
  await expect(page.locator('[data-outcome]')).toHaveCount(0);
  await page.getByRole('button', { name: 'Make a ripple' }).press('Enter');
  await expect(page.locator('[data-outcome="reach"]')).toHaveCount(1);
  const rightEdge = async () => {
    const ring = await page.locator('.pond-ring').boundingBox();
    return ring.x + ring.width;
  };
  expect(await rightEdge()).toBeGreaterThan((await points(page.locator('.pond-target'))).x);
  await page.getByRole('button', { name: 'Short spread' }).press('Enter');
  await expect(page.getByRole('button', { name: 'Near', exact: true })).toBeDisabled();
  await page.getByRole('button', { name: 'Make a ripple' }).press('Enter');
  await expect(page.locator('[data-outcome="miss"]')).toHaveCount(1);
  expect(await rightEdge()).toBeLessThan((await points(page.locator('.pond-target'))).x);
  await page.getByRole('button', { name: 'Back to world' }).press('Enter');
  await jump(page, 'Workshop');
  await page.getByRole('button', { name: 'Open the workshop' }).press('Enter');
  for (const i of [1, 2, 3]) await page.getByRole('button', { name: 'Connection ' + i + ', empty' }).press('Enter');
  await page.getByRole('button', { name: 'Switch', exact: true }).press('Enter');
  await expect(page.locator('.circuit-scene')).toHaveAttribute('data-lamp-lit', 'true');
  await page.getByRole('button', { name: 'Back to world' }).press('Enter');
  await expect(view(page)).toHaveAttribute('data-lamp-lit', 'true');
  expect(hits.every((url) => new URL(url).origin === new URL(page.url()).origin)).toBe(true);
});

test('restore, protected version, configurable controls and explicit reset', async ({ page }) => {
  await page.addInitScript((key) => {
    if (localStorage.getItem(key) === null) localStorage.setItem(key, '{"version":99}');
  }, saveKey);
  await page.goto('/');
  await page.getByRole('button', { name: 'Collect leaf paper token' }).first().press('Enter');
  expect((await saved(page)).version).toBe(99);
  await page.getByRole('button', { name: 'Controls', exact: true }).click();
  await expect(page.locator('#save-note')).toHaveText(/another version/);
  await page.getByRole('button', { name: 'Reset world', exact: true }).click();
  await page.getByRole('button', { name: 'Keep world' }).click();
  expect((await saved(page)).version).toBe(99);
  await page.getByRole('button', { name: 'Reset world', exact: true }).click();
  await page.getByRole('button', { name: 'Reset local world' }).click();
  expect((await saved(page)).world.inventory).toEqual([]);
  await page.getByLabel('Show camera buttons').uncheck();
  await page.getByRole('button', { name: 'Save now' }).click();
  await page.getByRole('button', { name: 'Restore saved' }).click();
  await expect(page.locator('#save-note')).toHaveText(/Restored/);
  await page.getByRole('button', { name: 'Close controls' }).click();
  await expect(page.getByRole('group', { name: 'Camera controls' })).toBeHidden();
  expect((await saved(page)).settings.cameraButtons).toBe(false);
});
