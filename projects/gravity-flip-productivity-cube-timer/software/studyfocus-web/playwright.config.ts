import { defineConfig } from '@playwright/test';
import fs from 'node:fs';

const PREINSTALLED_CHROME = '/opt/ms-playwright/chromium-1248/chrome-linux64/chrome';
const executablePath = fs.existsSync(PREINSTALLED_CHROME) ? PREINSTALLED_CHROME : undefined;

export default defineConfig({
  testDir: './tests',
  testMatch: /.*\.spec\.ts/,
  timeout: 30_000,
  retries: 0,
  use: {
    baseURL: process.env.BASE_URL || 'http://127.0.0.1:4173',
    headless: true,
    launchOptions: {
      executablePath,
      args: ['--no-sandbox', '--disable-dev-shm-usage'],
    },
  },
  reporter: [['list']],
});
