import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: process.env.STUDIO_OWNER_URL ? 'unified-owner.spec.js' : 'owner.spec.js',
  workers: 1,
  use: { channel: process.env.STUDIO_CHROMIUM ? undefined : 'chrome',
    launchOptions: { executablePath: process.env.STUDIO_CHROMIUM },
    viewport: { width: 1280, height: 900 } },
});
