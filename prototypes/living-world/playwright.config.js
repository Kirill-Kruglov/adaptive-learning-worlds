import { defineConfig } from '@playwright/test';

const port = Number(process.env.POND_TEST_PORT || 4173);
const browser = process.env.POND_BROWSER || 'chrome';
const executablePath = process.env.POND_CHROMIUM;
const ownerReviewUrl = process.env.POND_OWNER_REVIEW_URL;
const args = ['--enable-precise-memory-info'];
if (process.env.POND_SOFTWARE_GL === '1') args.push('--use-angle=swiftshader', '--enable-unsafe-swiftshader');

export default defineConfig({
  testDir: './tests',
  testMatch: '*.spec.js',
  workers: 1,
  timeout: 45_000,
  use: {
    baseURL: ownerReviewUrl || `http://127.0.0.1:${port}`,
    channel: executablePath || browser === 'chromium' ? undefined : browser,
    launchOptions: { args, executablePath },
    viewport: { width: 1180, height: 820 },
  },
  webServer: ownerReviewUrl ? undefined : {
    command: `node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port ${port} --strictPort`,
    url: `http://127.0.0.1:${port}`,
    reuseExistingServer: false,
  },
});
