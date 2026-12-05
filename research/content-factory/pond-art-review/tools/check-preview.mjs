import assert from 'node:assert/strict';
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { createRequire } from 'node:module';
import { resolve } from 'node:path';

const require = createRequire(new URL('../../../../prototypes/living-world/package.json', import.meta.url));
const { chromium } = require('@playwright/test');
const [url, captures] = process.argv.slice(2);
if (!url) throw new Error('Supply the review URL and optionally a directory for six canvas captures.');
const browser = await chromium.launch({ executablePath: process.env.POND_CHROMIUM });
console.log(`Chromium ${browser.version()}`);

const exportObservation = async (page) => {
  await page.locator('summary').click();
  const [download] = await Promise.all([page.waitForEvent('download'), page.locator('#export').click()]);
  return JSON.parse(await readFile(await download.path(), 'utf8')).observations;
};

try {
  if (captures) await mkdir(captures, { recursive: true });
  const observed = [];
  for (const pack of ['a', 'b']) {
    const page = await browser.newPage({ viewport: { width: 1140, height: 890 }, acceptDownloads: true });
    const errors = [];
    page.on('pageerror', (error) => errors.push(error.message));
    page.on('request', (request) => {
      if (!['data:', 'blob:'].includes(new URL(request.url()).protocol)) {
        assert.equal(new URL(request.url()).origin, new URL(url).origin);
      }
    });

    await page.goto(`${url}?pack=${pack}`);
    const scene = page.locator('#scene');
    await page.locator(`#scene[data-pack="${pack}"][data-view="day"]`).waitFor();
    const seen = [];
    const capture = async (name) => {
      await page.locator(`#scene[data-view="${name}"]`).waitFor();
      const data = await scene.locator('canvas').evaluate((canvas) => canvas.toDataURL().split(',')[1]);
      assert.ok(data.length > 5000);
      assert.ok(!seen.includes(data));
      seen.push(data);
      if (captures) await writeFile(resolve(captures, `${pack}-${name}.png`), Buffer.from(data, 'base64'));
    };
    await capture('day');
    await scene.evaluate((element) => {
      const poses = new Set();
      new MutationObserver(() => poses.add(element.dataset.pose)).observe(element, { attributeFilter: ['data-pose'] });
      element.observedPoses = poses;
    });
    await page.locator('#frog-target').click();
    await page.waitForFunction(() => document.querySelector('#scene').observedPoses.has('frog-land'));
    assert.deepEqual(await scene.evaluate((el) => [...el.observedPoses].slice(0, 3)),
      ['frog-crouch', 'frog-jump', 'frog-land']);

    const leaf = page.locator('#leaf-target');
    const start = await leaf.boundingBox();
    const x = start.x + start.width / 2;
    const y = start.y + start.height / 2;
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + 85, y + 18, { steps: 6 });
    await page.mouse.up();
    const moved = await leaf.boundingBox();
    assert.ok(moved.x > start.x + 80);
    await page.locator('#water-target').press('Enter');
    await page.locator('#light').click();
    await page.waitForTimeout(750);
    await capture('night');

    await page.locator('#dive').click();
    await capture('underwater');
    assert.equal(await page.locator('#frog-target').isVisible(), false);
    await page.locator('#fish-target').click();
    await page.locator(`[data-pack="${pack === 'a' ? 'b' : 'a'}"]`).click();
    await page.locator(`#scene[data-pack="${pack === 'a' ? 'b' : 'a'}"][data-view="underwater"]`).waitFor();
    await page.locator('#dive').click();
    await page.locator('#scene[data-view="night"]').waitFor();
    assert.deepEqual(await leaf.boundingBox(), moved);

    const observations = await exportObservation(page);
    assert.deepEqual(observations.map(({ sequence, action, object_id }) => [sequence, action, object_id]), [
      [1, 'tap', 'frog'], [2, 'move', 'leaf'], [3, 'tap', 'water'], [4, 'toggle', 'light'],
    ]);
    observations.forEach((item) => {
      assert.equal(item.schema_version, 1);
      assert.equal(item.experience_id, 'living-world.pond');
      assert.equal(item.experience_version, '0.1.0');
      assert.equal(item.assistance, 'unknown');
      assert.equal(item.event_id, `${item.session_id}:${item.sequence}`);
    });
    observed.push(observations.map(({ action, object_id, payload }) => ({ action, object_id, payload })));
    assert.deepEqual(errors, []);
    await page.close();
  }
  assert.deepEqual(observed[0], observed[1]);

  const phone = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true,
    deviceScaleFactor: 2, hasTouch: true, reducedMotion: 'reduce', acceptDownloads: true });
  await phone.goto(url);
  await phone.locator('#scene[data-view="day"]').waitFor();
  assert.equal(await phone.locator('#motion').getAttribute('aria-pressed'), 'true');
  const hit = phone.locator('#frog-target');
  const hitRect = await hit.boundingBox();
  assert.ok(hitRect.width >= 48 && hitRect.height >= 48);
  await hit.tap();
  assert.equal(await phone.locator('#scene').getAttribute('data-pose'), 'frog-rest');
  const leaf = phone.locator('#leaf-target');
  const start = await leaf.boundingBox();
  const cdp = await phone.context().newCDPSession(phone);
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchStart', touchPoints: [
    { x: start.x + start.width / 2, y: start.y + start.height / 2 },
  ] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchMove', touchPoints: [
    { x: start.x + start.width / 2 + 31, y: start.y + start.height / 2 },
  ] });
  await cdp.send('Input.dispatchTouchEvent', { type: 'touchCancel', touchPoints: [] });
  assert.deepEqual(await leaf.boundingBox(), start);
  await phone.locator('#dive').tap();
  await phone.locator('#fish-target').tap();
  assert.equal((await exportObservation(phone)).length, 1);
  console.log('Passed two art packs, six rendered environments, frog poses, drag/replay parity, and reduced-motion touch with drag cancellation.');
} finally {
  await browser.close();
}
