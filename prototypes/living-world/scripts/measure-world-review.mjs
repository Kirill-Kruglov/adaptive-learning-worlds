import { mkdir, writeFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { chromium } from '@playwright/test';

const url = process.argv[2] ?? 'http://127.0.0.1:4322/';
const folder = resolve(process.argv[3] ?? '.world-review/evidence');
await mkdir(folder, { recursive: true });
const browser = await chromium.launch({ executablePath: process.env.POND_CHROMIUM || undefined });
const samples = [];
try {
  for (const viewport of [{ width: 1320, height: 900 }, { width: 430, height: 830 }]) {
    const mobile = viewport.width < 500;
    for (let sample = 0; sample < 3; sample += 1) {
      const context = await browser.newContext({
        viewport, isMobile: mobile, hasTouch: mobile, deviceScaleFactor: mobile ? 2 : 1,
        serviceWorkers: 'block',
      });
      const page = await context.newPage();
      const start = performance.now();
      await page.goto(url);
      await page.locator('#world-app[data-ready="true"]').waitFor();
      const readyMs = performance.now() - start;
      const readings = await page.evaluate(async () => {
        const intervals = await new Promise((resolve) => {
          let previous;
          const values = [];
          const collect = (now) => {
            if (previous !== undefined) values.push(now - previous);
            previous = now;
            if (values.length === 120) resolve(values);
            else requestAnimationFrame(collect);
          };
          requestAnimationFrame(collect);
        });
        intervals.sort((a, b) => a - b);
        const entries = performance.getEntriesByType('resource');
        return {
          presentation: document.querySelector('#world-app').dataset.presentation,
          medianFrameMs: intervals[60],
          p95FrameMs: intervals[113],
          framesAbove25Ms: intervals.filter((value) => value > 25).length,
          canvasPixels: document.querySelector('canvas').width * document.querySelector('canvas').height,
          resourceBodyBytes: entries.reduce((total, entry) => total + entry.encodedBodySize, 0),
          resourceCount: entries.length,
        };
      });
      samples.push({ viewport, mobile, sample: sample + 1, readyMs, ...readings });
      if (sample === 0) {
        await page.screenshot({ path: resolve(folder, mobile ? 'map-touch.png' : 'map-desktop.png') });
        await page.locator('[data-place="pond"]').click();
        await page.locator('.map-pin[data-object="pond.research"]').click();
        await page.getByRole('button', { name: 'Make a ripple' }).click();
        await page.screenshot({ path: resolve(folder, mobile ? 'pond-touch.png' : 'pond-desktop.png') });
        await page.getByRole('button', { name: 'Back to map' }).click();
        await page.locator('[data-place="workshop"]').click();
        await page.locator('.map-pin[data-object="workshop.circuit"]').click();
        for (const part of ['first', 'second', 'switch']) await page.locator(`[data-part="${part}"]`).click();
        await page.screenshot({ path: resolve(folder, mobile ? 'workshop-touch.png' : 'workshop-desktop.png') });
      }
      await context.close();
    }
  }
  const record = { browser: browser.version(), url, samples };
  await writeFile(resolve(folder, 'metrics.json'), JSON.stringify(record, null, 2) + '\n');
  console.log(JSON.stringify(record, null, 2));
} finally {
  await browser.close();
}
