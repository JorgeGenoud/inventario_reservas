import { defineConfig, devices } from '@playwright/test'

export default defineConfig({
  testDir: './src/react/tests',
  timeout: 30000,
  expect: {
    timeout: 5000,
  },
  fullyParallel: true,
  workers: 'autodetect',
  reporter: ['list', 'dot'],
  outputDir: './.playwright/test-results',

  use: {
    baseURL: 'http://127.0.0.1:5173',
    browser: 'chromium',
    viewport: { width: 1920, height: 1080 },
    headless: true,
    ignoreHTTPSErrors: true,
    ...devices['Desktop Chrome'],
  },

  projects: [
    {
      name: 'Chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'Firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'WebKit',
      use: { ...devices['Desktop Safari'] },
    },
  ],
})