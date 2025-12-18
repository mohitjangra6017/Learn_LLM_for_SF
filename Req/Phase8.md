# AI Data Builder for Salesforce Testing

## CI/CD Integration Guide

---

## 1. Purpose

This document defines **how to integrate the AI Data Builder into CI/CD pipelines** so Salesforce UI, API, and automation tests can run **fully unattended**, with **reliable test data creation and cleanup**.

This ensures:

* Zero manual test data setup
* Stable automation runs
* Faster feedback in pull requests

---

## 2. Supported CI/CD Platforms (MVP)

* GitHub Actions
* GitLab CI
* Azure DevOps
* Jenkins

(Design is platform-agnostic)

---

## 3. Integration Patterns

### 3.1 Pre-Test Data Setup (Most Common)

```
CI Pipeline
↓
Create Test Data (AI Data Builder)
↓
Run Automation Tests
↓
Cleanup Test Data
```

### 3.2 On-Demand Data Creation (Advanced)

Automation tests dynamically request data **during execution** (API-first approach).

---

## 4. Required Configuration

### 4.1 Environment Variables

```
AI_DATA_BUILDER_URL=https://api.aidatabuilder.com
AI_DATA_BUILDER_TOKEN=********
SALESFORCE_ORG_ALIAS=UAT
```

---

## 5. GitHub Actions – Reference Implementation

### 5.1 Sample Workflow

```yaml
name: Salesforce Automation Tests

on: [push]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: Create Test Data
        run: |
          curl -X POST "$AI_DATA_BUILDER_URL/api/v1/data/create" \
          -H "Authorization: Bearer $AI_DATA_BUILDER_TOKEN" \
          -H "Content-Type: application/json" \
          -d '{"scenarioName":"CPQ Renewal – USD – Discount Approval"}' > data.json

      - name: Run Tests
        run: npm run test

      - name: Cleanup Test Data
        if: always()
        run: |
          RUN_ID=$(jq -r '.runId' data.json)
          curl -X POST "$AI_DATA_BUILDER_URL/api/v1/data/cleanup" \
          -H "Authorization: Bearer $AI_DATA_BUILDER_TOKEN" \
          -H "Content-Type: application/json" \
          -d '{"runId":"'$RUN_ID'"}'
```

---

## 6. Playwright Integration Example

```ts
import { request } from '@playwright/test';

export async function setupTestData() {
  const api = await request.newContext();
  const response = await api.post('/api/v1/data/create', {
    data: { scenarioName: 'CPQ Renewal – USD – Discount Approval' }
  });
  return response.json();
}
```

---

## 7. Failure Handling in CI

### Best Practices

* Always run cleanup in `finally` or `if: always()`
* Fail pipeline if data creation fails
* Log runId for traceability

---

## 8. Parallel Execution Strategy

* Use unique `runId` per job
* Avoid shared data
* Enable concurrent CI jobs safely

---

## 9. Security Considerations

* Store tokens in CI secrets
* Scope tokens per org
* Rotate tokens periodically

---

## 10. Success Metrics

* Zero manual data setup
* Stable CI runs
* Reduced flaky test failures

---

## 11. Common Pitfalls & Solutions

| Issue           | Solution               |
| --------------- | ---------------------- |
| Data conflicts  | Use isolated runId     |
| Governor limits | Reduce data volume     |
| Cleanup failure | TTL-based auto cleanup |

---

## 12. Next Optional Documents

1. User Onboarding Guide
2. Security & Compliance Design
3. Phase-2 Roadmap

---

**Document Status:** Draft – Ready for Use
