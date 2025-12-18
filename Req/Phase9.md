# AI Data Builder for Salesforce Testing

## User Onboarding & Usage Guide

---

## 1. Purpose

This document explains **how end users (QA, Developers, Admins)** should onboard, configure, and use the **AI Data Builder** in daily Salesforce development and testing activities.

The guide is designed to:

* Reduce onboarding time
* Ensure correct usage
* Promote best practices
* Enable self-service adoption

---

## 2. Target Users & Responsibilities

### 2.1 QA / Automation Engineers

* Use AI Data Builder to create test data before automation runs
* Replay and clean up datasets
* Generate negative and edge-case data

### 2.2 Salesforce Developers

* Create data for local testing
* Validate changes before deployment
* Debug failures using AI explanations

### 2.3 Salesforce Admins

* Approve org access
* Monitor data usage
* Enforce cleanup policies

---

## 3. First-Time Onboarding Flow

### Step 1: Salesforce Org Connection

1. Login to AI Data Builder
2. Click **Connect Salesforce Org**
3. Authenticate via OAuth
4. Select Org Type (Dev / QA / UAT)

✔ Metadata sync starts automatically

---

### Step 2: Scenario Configuration

Users can:

* Select prebuilt scenarios
* Create custom scenarios
* Tag scenarios by test type

Example scenarios:

* CPQ Renewal – USD
* New Business – Multi Currency
* Trial to Paid Conversion

---

### Step 3: Access Setup

* Assign API tokens for CI/CD
* Define user roles (Read / Create / Cleanup)

---

## 4. Daily Usage Workflows

---

### 4.1 Automation Test Workflow (Recommended)

1. Trigger CI pipeline
2. AI Data Builder creates test data
3. Automation tests run
4. Cleanup executes automatically

No manual data setup required.

---

### 4.2 Manual Testing Workflow

1. Select scenario
2. Click **Create Data**
3. Copy generated record IDs
4. Perform manual validation
5. Cleanup when done

---

### 4.3 Developer Debugging Workflow

1. Run failing test
2. Replay same dataset
3. Debug with consistent data

---

## 5. Using Data Replay & Versioning

* Every run generates a `runId`
* Use runId to:

  * Replay identical data
  * Share datasets across team

This ensures reproducibility.

---

## 6. Negative & Edge Case Testing

Users can enable:

* Boundary values
* Validation failures
* Approval rejections

Example:

> "Generate data that fails discount approval"

---

## 7. Best Practices

* Always use scenario-based data
* Avoid hard-coded IDs
* Enable auto-cleanup in CI
* Use replay for debugging

---

## 8. Common Mistakes & How to Avoid Them

| Mistake                   | Solution             |
| ------------------------- | -------------------- |
| Data conflicts            | Use runId isolation  |
| Cleanup skipped           | Enable auto-cleanup  |
| Overuse of prod-like data | Use masking features |

---

## 9. Security & Compliance Guidelines

* Never share API tokens
* Use least-privilege roles
* Avoid PII in test data

---

## 10. Troubleshooting

### Common Issues

* Metadata sync delay
* Validation rule errors

### Resolution

* Retry after sync
* Check AI error explanation

---

## 11. Support & Feedback

* Report issues via internal ticketing
* Provide scenario feedback to improve AI accuracy

---

## 12. Success Metrics

* Reduced onboarding time
* Increased automation stability
* Reduced manual data creation

---

**Document Status:** Approved for User Adoption
