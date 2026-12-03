import { defineConfig } from '@playwright/test';

const port = Number(process.env.WORLD_TEST_PORT || 4211);
export default defineConfig({
  testDir: './world-first/tests',
  testMatch: 'world-first.spec.js',
  workers: 1,
  use: {
    channel: process.env.POND_BROWSER || 'chrome',
    baseURL: 'http://127.0.0.1:' + port,
    viewport: { width: 1080, height: 800 },
  },
  webServer: {
    command: 'node node_modules/vite/bin/vite.js preview world-first --host 127.0.0.1 --port ' + port + ' --strictPort',
    url: 'http://127.0.0.1:' + port + '/',
    reuseExistingServer: false,
  },
});
