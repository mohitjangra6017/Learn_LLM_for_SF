/**
 * AI Data Builder - Cypress Custom Commands for Test Data
 * Task #33: CI/CD Integration Examples
 */

const API_BASE_URL = Cypress.env('AI_DATA_BUILDER_URL') || 'http://localhost:8000';

interface ScenarioOptions {
  scenario_id: string;
  overrides?: Record<string, Record<string, any>>;
  count_multiplier?: number;
  auto_cleanup_hours?: number;
}

interface CreatedRecord {
  type: string;
  id: string;
}

interface TestDataResponse {
  job_id: number;
  runId: string;
  status: string;
  created_records: CreatedRecord[];
}

// Extend Cypress chainable interface
declare global {
  namespace Cypress {
    interface Chainable {
      createTestDataFromScenario(options: ScenarioOptions): Chainable<TestDataResponse>;
      createTestDataFromPrompt(prompt: string): Chainable<TestDataResponse>;
      cleanupTestData(jobId: number): Chainable<void>;
      waitForJob(jobId: number): Chainable<TestDataResponse>;
    }
  }
}

/**
 * Create test data from a predefined scenario
 */
Cypress.Commands.add('createTestDataFromScenario', (options: ScenarioOptions) => {
  cy.request({
    method: 'POST',
    url: `${API_BASE_URL}/api/v1/scenarios/${options.scenario_id}/execute`,
    headers: {
      'Content-Type': 'application/json',
      'Idempotency-Key': `cypress-${options.scenario_id}-${Date.now()}`
    },
    body: {
      scenario_id: options.scenario_id,
      overrides: options.overrides,
      count_multiplier: options.count_multiplier || 1,
      auto_cleanup_hours: options.auto_cleanup_hours || 24
    }
  }).then((response) => {
    expect(response.status).to.eq(200);
    return cy.waitForJob(response.body.job_id);
  });
});

/**
 * Create test data from an AI prompt
 */
Cypress.Commands.add('createTestDataFromPrompt', (prompt: string) => {
  cy.request({
    method: 'POST',
    url: `${API_BASE_URL}/blueprint/generate`,
    headers: {
      'Content-Type': 'application/json'
    },
    body: {
      prompt,
      primaryObject: 'Account'
    }
  }).then((blueprintResponse) => {
    expect(blueprintResponse.status).to.eq(200);
    
    return cy.request({
      method: 'POST',
      url: `${API_BASE_URL}/api/v1/data/generate`,
      headers: {
        'Content-Type': 'application/json',
        'Idempotency-Key': `cypress-prompt-${Date.now()}`
      },
      body: {
        blueprint: blueprintResponse.body.blueprint,
        prompt
      }
    }).then((execResponse) => {
      expect(execResponse.status).to.eq(200);
      return cy.waitForJob(execResponse.body.job_id);
    });
  });
});

/**
 * Wait for a job to complete
 */
Cypress.Commands.add('waitForJob', (jobId: number) => {
  const checkStatus = (attempt: number = 0): Cypress.Chainable<TestDataResponse> => {
    if (attempt > 30) {
      throw new Error(`Job ${jobId} timed out after 60 seconds`);
    }
    
    return cy.request({
      method: 'GET',
      url: `${API_BASE_URL}/execution/${jobId}/status`,
      failOnStatusCode: false
    }).then((response) => {
      if (response.body.status === 'COMPLETED') {
        // Get created records
        return cy.request({
          method: 'GET',
          url: `${API_BASE_URL}/execution/jobs`
        }).then((jobsResponse) => {
          const job = jobsResponse.body.jobs.find((j: any) => j.id === jobId);
          return {
            job_id: jobId,
            runId: `RUN-${String(jobId).padStart(5, '0')}`,
            status: 'COMPLETED',
            created_records: job?.created_records || []
          };
        });
      }
      
      if (response.body.status === 'FAILED') {
        throw new Error(`Job ${jobId} failed`);
      }
      
      // Wait and retry
      cy.wait(2000);
      return checkStatus(attempt + 1);
    });
  };
  
  return checkStatus();
});

/**
 * Cleanup test data
 */
Cypress.Commands.add('cleanupTestData', (jobId: number) => {
  cy.request({
    method: 'DELETE',
    url: `${API_BASE_URL}/execution/jobs/${jobId}`,
    failOnStatusCode: false
  });
});

export {};

