import { writeFile } from 'node:fs/promises';
import { chromium } from '@playwright/test';

const origin = new URL(process.argv[2] ?? 'http://127.0.0.1:4318/');
const output = process.argv[3];
const args = ['--enable-precise-memory-info'];
if (process.env.POND_SOFTWARE_GL === '1') args.push('--use-angle=swiftshader', '--enable-unsafe-swiftshader');
const browser = await chromium.launch({ executablePath: process.env.POND_CHROMIUM, args });
const result = { browser: browser.version(), softwareGl: process.env.POND_SOFTWARE_GL === '1', runs: [] };
try {
  for (let pass = 0; pass < 3; pass++) {
    const packs = pass % 2 ? ['b', 'a', 'placeholder'] : ['placeholder', 'a', 'b'];
    for (const pack of packs) {
      const context = await browser.newContext({ serviceWorkers: 'block', viewport: { width: 1180, height: 820 } });
      try {
        await context.addInitScript(() => {
          const observer = new MutationObserver(() => {
            if (!document.querySelector('#scene[data-ready=true]')) return;
            observer.disconnect();
            window.ownerLoadSample = {
              readyMs: performance.now(),
              heapBytes: performance.memory?.usedJSHeapSize ?? null,
              deviceMemoryGiB: navigator.deviceMemory ?? null,
              assetEncodedBytes: performance.getEntriesByType('resource').reduce((bytes, entry) =>
                new URL(entry.name).origin === location.origin ? bytes + entry.encodedBodySize : bytes, 0),
            };
          });
          observer.observe(document, { subtree: true, childList: true, attributes: true });
        });
        const page = await context.newPage();
        const url = new URL(origin);
        url.searchParams.set('pack', pack);
        url.searchParams.set('benchmark', '1');
        await page.goto(url.href);
        await page.locator('#scene[data-ready=true][data-pack="' + pack + '"]').waitFor();
        await page.waitForFunction(() => window.pondBenchmark && window.ownerLoadSample);
        const load = await page.evaluate(() => window.ownerLoadSample);
        const frames = await page.evaluate(() => window.pondBenchmark());
        result.runs.push({ pass: pass + 1, pack, load, frames });
      } finally {
        await context.close();
      }
    }
  }
} finally {
  await browser.close();
}
const report = JSON.stringify(result, null, 2) + '\n';
if (output) await writeFile(output, report);
else process.stdout.write(report);
