import { writeFile } from 'node:fs/promises';
import { expect, test } from '@playwright/test';

test('collect comparable WebGL and initial asset snapshots', async ({ browser, baseURL }, testInfo) => {
  test.setTimeout(120_000);
  const runs = [];
  for (const engines of [['pixi', 'phaser'], ['phaser', 'pixi'], ['pixi', 'phaser']]) {
    for (const engine of engines) {
      const context = await browser.newContext({
        baseURL, viewport: { width: 1180, height: 820 }, deviceScaleFactor: 1,
        serviceWorkers: 'block',
      });
      try {
        const page = await context.newPage();
        await page.goto(`/?engine=${engine}&benchmark=1`);
        await expect(page.locator('#scene')).toHaveAttribute('data-ready', 'true');
        await page.waitForFunction(() => typeof window.pondBenchmark === 'function');
        const assets = await page.evaluate(() => {
          const entries = [...performance.getEntriesByType('navigation'), ...performance.getEntriesByType('resource')];
          return entries.flatMap((entry) => {
            const url = new URL(entry.name);
            if (url.origin !== location.origin || url.pathname.includes('/benchmark-')) return [];
            return [{
              file: url.pathname, encodedBodyBytes: entry.encodedBodySize, decodedBodyBytes: entry.decodedBodySize,
            }];
          });
        });
        const measurement = await page.evaluate(() => window.pondBenchmark());
        expect(measurement.samples).toBe(240);
        expect(measurement.renderer).not.toBeNull();
        expect(measurement.webgl).toMatch(/^WebGL 1/);
        expect(assets.some((asset) => asset.file.includes(`/${engine}-`))).toBe(true);
        expect(assets.some((asset) => /\/(phaser|pixi)-/.test(asset.file) && !asset.file.includes(`/${engine}-`))).toBe(false);
        runs.push({ engine, assets, ...measurement });
      } finally {
        await context.close();
      }
    }
  }
  const result = { chrome: browser.version(), viewport: [1180, 820], deviceScaleFactor: 1, runs };
  const artifact = testInfo.outputPath('desktop.json');
  await writeFile(artifact, JSON.stringify(result, null, 2) + '\n');
  await testInfo.attach('desktop comparison', { path: artifact, contentType: 'application/json' });
});
