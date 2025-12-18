/**
 * AI Data Builder - Example Playwright Test
 * Task #33: CI/CD Integration Examples
 * 
 * This file demonstrates how to use AI Data Builder
 * to create test data for Playwright tests.
 */

import { test, expect } from '@playwright/test';
import {
  createTestDataFromScenario,
  createTestDataFromPrompt,
  cleanupTestData,
  checkApiLimits
} from './test-data-setup';

// Store job IDs for cleanup
const jobIdsToCleanup: number[] = [];

test.describe('Sales Opportunity Flow', () => {
  
  test.beforeAll(async () => {
    // Check API limits before running tests
    const canProceed = await checkApiLimits(50);
    if (!canProceed) {
      throw new Error('Insufficient API limits to run tests');
    }
  });

  test.afterAll(async () => {
    // Cleanup all created test data
    for (const jobId of jobIdsToCleanup) {
      await cleanupTestData(jobId);
    }
  });

  test('should create Account with Contact and verify in Salesforce', async ({ page }) => {
    // Create test data using predefined scenario
    const testData = await createTestDataFromScenario({
      scenario_id: 'basic_account_contact',
      auto_cleanup_hours: 1
    });
    
    jobIdsToCleanup.push(testData.job_id);
    
    expect(testData.status).toBe('COMPLETED');
    expect(testData.created_records).toBeDefined();
    expect(testData.created_records!.length).toBeGreaterThan(0);
    
    // Find Account ID
    const accountRecord = testData.created_records!.find(r => r.type === 'Account');
    expect(accountRecord).toBeDefined();
    
    // Now use the Account ID in your Salesforce UI test
    // Example: Navigate to the account in Salesforce
    // await page.goto(`${SALESFORCE_URL}/${accountRecord!.id}`);
    // ... your test assertions
    
    console.log('Created Account:', accountRecord!.id);
  });

  test('should create Sales Pipeline data', async ({ page }) => {
    // Create test data using sales pipeline scenario
    const testData = await createTestDataFromScenario({
      scenario_id: 'sales_opportunity_pipeline',
      overrides: {
        Account: {
          Name: 'Playwright Test Company',
          Industry: 'Technology'
        },
        Opportunity: {
          Amount: 500000
        }
      }
    });
    
    jobIdsToCleanup.push(testData.job_id);
    
    expect(testData.status).toBe('COMPLETED');
    
    // Find created records
    const account = testData.created_records!.find(r => r.type === 'Account');
    const contact = testData.created_records!.find(r => r.type === 'Contact');
    const opportunity = testData.created_records!.find(r => r.type === 'Opportunity');
    
    expect(account).toBeDefined();
    expect(contact).toBeDefined();
    expect(opportunity).toBeDefined();
    
    console.log('Created test data:', {
      accountId: account!.id,
      contactId: contact!.id,
      opportunityId: opportunity!.id
    });
  });

  test('should create data from AI prompt', async ({ page }) => {
    // Use AI to generate and create test data
    const testData = await createTestDataFromPrompt(
      'Create an Account named "AI Test Corp" with 2 Contacts'
    );
    
    jobIdsToCleanup.push(testData.job_id);
    
    expect(testData.status).toBe('COMPLETED');
    expect(testData.created_records!.length).toBeGreaterThanOrEqual(3); // 1 Account + 2 Contacts
  });

  test('should create batch of Leads for marketing test', async ({ page }) => {
    const testData = await createTestDataFromScenario({
      scenario_id: 'lead_batch',
      count_multiplier: 2, // Create 20 leads instead of 10
      auto_cleanup_hours: 2
    });
    
    jobIdsToCleanup.push(testData.job_id);
    
    expect(testData.status).toBe('COMPLETED');
    
    const leads = testData.created_records!.filter(r => r.type === 'Lead');
    expect(leads.length).toBe(20);
    
    console.log(`Created ${leads.length} leads for testing`);
  });
});

test.describe('Support Case Flow', () => {
  
  test('should create case hierarchy for support testing', async ({ page }) => {
    const testData = await createTestDataFromScenario({
      scenario_id: 'case_hierarchy'
    });
    
    jobIdsToCleanup.push(testData.job_id);
    
    expect(testData.status).toBe('COMPLETED');
    
    const caseRecord = testData.created_records!.find(r => r.type === 'Case');
    expect(caseRecord).toBeDefined();
    
    // Test your support case workflows
    // await page.goto(`${SALESFORCE_URL}/${caseRecord!.id}`);
    
    console.log('Created Case:', caseRecord!.id);
  });
});

test.describe('Performance Tests', () => {
  
  test('should handle bulk account creation', async ({ page }) => {
    // Use bulk scenario for performance testing
    const testData = await createTestDataFromScenario({
      scenario_id: 'bulk_accounts',
      auto_cleanup_hours: 1
    });
    
    jobIdsToCleanup.push(testData.job_id);
    
    expect(testData.status).toBe('COMPLETED');
    
    const accounts = testData.created_records!.filter(r => r.type === 'Account');
    expect(accounts.length).toBe(100);
    
    console.log(`Created ${accounts.length} accounts for bulk testing`);
  });
});

