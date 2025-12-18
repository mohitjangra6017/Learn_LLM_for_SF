/**
 * AI Data Builder - Playwright Test Data Setup Utilities
 * Task #33: CI/CD Integration Examples
 * 
 * This file provides utility functions for creating and managing
 * Salesforce test data in Playwright tests.
 */

import { expect } from '@playwright/test';

// Configuration
const API_BASE_URL = process.env.AI_DATA_BUILDER_URL || 'http://localhost:8000';
const API_TIMEOUT = 60000; // 60 seconds for data creation

interface DataResponse {
  job_id: number;
  runId: string;
  status: string;
  created_records?: { type: string; id: string }[];
}

interface ScenarioOptions {
  scenario_id: string;
  overrides?: Record<string, Record<string, any>>;
  count_multiplier?: number;
  auto_cleanup_hours?: number;
}

interface BlueprintOptions {
  blueprint: Record<string, any>;
  prompt?: string;
}

/**
 * Creates test data using a predefined scenario
 */
export async function createTestDataFromScenario(
  options: ScenarioOptions
): Promise<DataResponse> {
  const response = await fetch(
    `${API_BASE_URL}/api/v1/scenarios/${options.scenario_id}/execute`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Idempotency-Key': `playwright-${options.scenario_id}-${Date.now()}`
      },
      body: JSON.stringify({
        scenario_id: options.scenario_id,
        overrides: options.overrides,
        count_multiplier: options.count_multiplier || 1,
        auto_cleanup_hours: options.auto_cleanup_hours || 24
      })
    }
  );

  if (!response.ok) {
    throw new Error(`Failed to create test data: ${await response.text()}`);
  }

  const data = await response.json();
  
  // Wait for job completion
  return await waitForJobCompletion(data.job_id);
}

/**
 * Creates test data from a custom blueprint
 */
export async function createTestDataFromBlueprint(
  options: BlueprintOptions
): Promise<DataResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/data/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Idempotency-Key': `playwright-blueprint-${Date.now()}`
    },
    body: JSON.stringify({
      blueprint: options.blueprint,
      prompt: options.prompt || 'Playwright test data'
    })
  });

  if (!response.ok) {
    throw new Error(`Failed to create test data: ${await response.text()}`);
  }

  const data = await response.json();
  
  // Wait for job completion
  return await waitForJobCompletion(data.job_id);
}

/**
 * Creates test data using AI generation from a prompt
 */
export async function createTestDataFromPrompt(prompt: string): Promise<DataResponse> {
  const response = await fetch(`${API_BASE_URL}/blueprint/generate`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Idempotency-Key': `playwright-prompt-${Date.now()}`
    },
    body: JSON.stringify({
      prompt,
      primaryObject: 'Account' // Default, will be auto-detected
    })
  });

  if (!response.ok) {
    throw new Error(`Failed to generate blueprint: ${await response.text()}`);
  }

  const blueprintData = await response.json();
  
  // Execute the generated blueprint
  return await createTestDataFromBlueprint({
    blueprint: blueprintData.blueprint,
    prompt
  });
}

/**
 * Waits for a job to complete
 */
export async function waitForJobCompletion(
  jobId: number,
  timeout: number = API_TIMEOUT
): Promise<DataResponse> {
  const startTime = Date.now();
  
  while (Date.now() - startTime < timeout) {
    const response = await fetch(`${API_BASE_URL}/execution/${jobId}/status`);
    
    if (!response.ok) {
      throw new Error(`Failed to get job status: ${await response.text()}`);
    }

    const data = await response.json();
    
    if (data.status === 'COMPLETED') {
      // Get created records
      const jobsResponse = await fetch(`${API_BASE_URL}/execution/jobs`);
      const jobsData = await jobsResponse.json();
      const job = jobsData.jobs.find((j: any) => j.id === jobId);
      
      return {
        job_id: jobId,
        runId: `RUN-${String(jobId).padStart(5, '0')}`,
        status: 'COMPLETED',
        created_records: job?.created_records || []
      };
    }
    
    if (data.status === 'FAILED') {
      throw new Error(`Job failed: ${JSON.stringify(data.logs)}`);
    }

    // Wait 2 seconds before checking again
    await new Promise(resolve => setTimeout(resolve, 2000));
  }

  throw new Error(`Job ${jobId} timed out after ${timeout}ms`);
}

/**
 * Cleans up test data by job ID
 */
export async function cleanupTestData(jobId: number): Promise<void> {
  const response = await fetch(`${API_BASE_URL}/execution/jobs/${jobId}`, {
    method: 'DELETE'
  });

  if (!response.ok) {
    console.warn(`Failed to cleanup job ${jobId}: ${await response.text()}`);
  }
}

/**
 * Replays a previous job
 */
export async function replayJob(runId: string): Promise<DataResponse> {
  const response = await fetch(`${API_BASE_URL}/api/v1/data/replay`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Idempotency-Key': `playwright-replay-${Date.now()}`
    },
    body: JSON.stringify({ runId })
  });

  if (!response.ok) {
    throw new Error(`Failed to replay job: ${await response.text()}`);
  }

  const data = await response.json();
  return await waitForJobCompletion(data.job_id);
}

/**
 * Gets available scenarios
 */
export async function getAvailableScenarios(): Promise<any[]> {
  const response = await fetch(`${API_BASE_URL}/api/v1/scenarios`);
  
  if (!response.ok) {
    throw new Error(`Failed to get scenarios: ${await response.text()}`);
  }

  const data = await response.json();
  return data.scenarios;
}

/**
 * Checks API limits before creating data
 */
export async function checkApiLimits(requiredCalls: number = 10): Promise<boolean> {
  try {
    const response = await fetch(
      `${API_BASE_URL}/api/v1/limits/check?required_api_calls=${requiredCalls}`
    );
    
    if (!response.ok) {
      return true; // Default to allowing if check fails
    }

    const data = await response.json();
    return data.can_proceed;
  } catch (error) {
    console.warn('Could not check API limits:', error);
    return true;
  }
}

