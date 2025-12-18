/**
 * AI Data Builder - Example Cypress Test
 * Task #33: CI/CD Integration Examples
 */

import '../support/test-data';

describe('Sales Flow Tests with AI Data Builder', () => {
  const jobsToCleanup: number[] = [];

  after(() => {
    // Cleanup all created test data
    jobsToCleanup.forEach((jobId) => {
      cy.cleanupTestData(jobId);
    });
  });

  it('should create Account and Contact for testing', () => {
    cy.createTestDataFromScenario({
      scenario_id: 'basic_account_contact',
      auto_cleanup_hours: 1
    }).then((testData) => {
      jobsToCleanup.push(testData.job_id);
      
      expect(testData.status).to.eq('COMPLETED');
      expect(testData.created_records.length).to.be.greaterThan(0);
      
      const account = testData.created_records.find(r => r.type === 'Account');
      expect(account).to.exist;
      
      cy.log(`Created Account: ${account!.id}`);
      
      // Now you can use the account ID in your Salesforce UI tests
      // cy.visit(`${Cypress.env('SALESFORCE_URL')}/${account!.id}`);
    });
  });

  it('should create Sales Pipeline data', () => {
    cy.createTestDataFromScenario({
      scenario_id: 'sales_opportunity_pipeline',
      overrides: {
        Account: {
          Name: 'Cypress Test Company',
          Industry: 'Technology'
        }
      }
    }).then((testData) => {
      jobsToCleanup.push(testData.job_id);
      
      expect(testData.status).to.eq('COMPLETED');
      
      const account = testData.created_records.find(r => r.type === 'Account');
      const opportunity = testData.created_records.find(r => r.type === 'Opportunity');
      
      expect(account).to.exist;
      expect(opportunity).to.exist;
      
      cy.log(`Account: ${account!.id}, Opportunity: ${opportunity!.id}`);
    });
  });

  it('should create test data from AI prompt', () => {
    cy.createTestDataFromPrompt(
      'Create an Account for testing with one Contact'
    ).then((testData) => {
      jobsToCleanup.push(testData.job_id);
      
      expect(testData.status).to.eq('COMPLETED');
      expect(testData.created_records.length).to.be.greaterThan(0);
    });
  });

  it('should create batch of Leads', () => {
    cy.createTestDataFromScenario({
      scenario_id: 'lead_batch',
      count_multiplier: 1
    }).then((testData) => {
      jobsToCleanup.push(testData.job_id);
      
      const leads = testData.created_records.filter(r => r.type === 'Lead');
      expect(leads.length).to.eq(10);
      
      cy.log(`Created ${leads.length} leads`);
    });
  });
});

describe('Support Case Tests', () => {
  const jobsToCleanup: number[] = [];

  after(() => {
    jobsToCleanup.forEach((jobId) => {
      cy.cleanupTestData(jobId);
    });
  });

  it('should create case with parent records', () => {
    cy.createTestDataFromScenario({
      scenario_id: 'case_hierarchy'
    }).then((testData) => {
      jobsToCleanup.push(testData.job_id);
      
      const caseRecord = testData.created_records.find(r => r.type === 'Case');
      expect(caseRecord).to.exist;
      
      cy.log(`Created Case: ${caseRecord!.id}`);
    });
  });
});

