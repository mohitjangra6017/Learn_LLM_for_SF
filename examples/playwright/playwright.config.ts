/**
 * Playwright Configuration for AI Data Builder Tests
 */

import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './',
  fullyParallel: false, // Run tests sequentially to manage Salesforce limits
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  workers: 1, // Single worker to avoid race conditions with test data
  reporter: [
    ['html'],
    ['junit', { outputFile: 'results.xml' }]
  ],
  
  use: {
    trace: 'on-first-retry',
    video: 'on-first-retry',
  },

  projects: [
    {
      name: 'setup',
      testMatch: /global.setup\.ts/,
    },
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
      dependencies: ['setup'],
    },
  ],

  // Global timeout for tests
  timeout: 120000, // 2 minutes to allow for data creation
  
  // Test data creation can be slow
  expect: {
    timeout: 30000,
  },
});

