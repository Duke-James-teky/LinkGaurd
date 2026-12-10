import process from 'node:process'
import { defineConfig } from '@playwright/test'

const e2ePort = 4174
const e2eBaseUrl = `http://127.0.0.1:${e2ePort}`

export default defineConfig({
  testDir: './e2e',
  testMatch: '**/*.spec.js',
  fullyParallel: true,
  reporter: 'list',
  use: {
    baseURL: e2eBaseUrl,
    browserName: 'chromium',
    headless: true,
    trace: 'retain-on-failure',
  },
  webServer: {
    command: `npm run dev -- --host 127.0.0.1 --port ${e2ePort} --strictPort`,
    url: e2eBaseUrl,
    // Always launch an isolated server so tests cannot silently reuse a stale app.
    reuseExistingServer: false,
    timeout: 30_000,
  },
})
