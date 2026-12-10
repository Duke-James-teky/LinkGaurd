import { defineConfig } from '@playwright/test'

export default defineConfig({
  // Vitest owns *.test.* and src/__tests__; Playwright should only collect
  // browser end-to-end specs.
  testIgnore: ['**/*.test.{js,jsx,ts,tsx}', '**/__tests__/**'],
})
