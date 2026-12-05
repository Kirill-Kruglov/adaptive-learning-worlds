import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: 'world.spec.js',
  outputDir: './test-results/world',
  workers: 1,
  use: {
    browserName: 'chromium',
    viewport: { width: 1320, height: 900 },
    baseURL: process.env.POND_WORLD_URL ?? 'http://127.0.0.1:4322',
    launchOptions: process.env.POND_CHROMIUM ? { executablePath: process.env.POND_CHROMIUM } : {},
  },
});
