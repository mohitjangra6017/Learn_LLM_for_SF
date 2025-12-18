/**
 * Cypress Configuration for AI Data Builder Tests
 */

import { defineConfig } from 'cypress';

export default defineConfig({
  e2e: {
    baseUrl: 'https://your-instance.my.salesforce.com',
    supportFile: 'support/test-data.ts',
    specPattern: 'e2e/**/*.cy.ts',
    defaultCommandTimeout: 30000,
    requestTimeout: 60000, // Allow time for data creation
    responseTimeout: 60000,
    video: true,
    screenshotOnRunFailure: true,
    retries: {
      runMode: 1,
      openMode: 0
    }
  },
  env: {
    AI_DATA_BUILDER_URL: 'http://localhost:8000',
    SALESFORCE_URL: 'https://your-instance.my.salesforce.com'
  }
});

