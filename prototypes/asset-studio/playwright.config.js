import { defineConfig } from '@playwright/test';

export default defineConfig({
  testDir: './tests',
  testMatch: 'owner.spec.js',
  workers: 1,
  use: { channel: 'chrome', viewport: { width: 1280, height: 900 } },
});
