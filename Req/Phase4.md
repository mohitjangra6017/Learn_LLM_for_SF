# AI Data Builder for Salesforce Testing

## API Contract Specification

---

## 1. Purpose

This document defines the **API contracts** for the AI Data Builder platform. These APIs will be consumed by:

* Automation frameworks (Playwright, Cypress, Selenium, API tests)
* CI/CD pipelines
* Optional Web UI

The goal is to provide **stable, predictable, automation-friendly APIs** that enable test data creation, validation, replay, and cleanup.

---

## 2. API Design Principles

* RESTful, JSON-based
* API-first (no UI dependency)
* Idempotent where possible
* Clear error codes & messages
* Safe for CI/CD execution

---

## 3. Authentication & Authorization

### 3.1 Auth Method

* OAuth 2.0 (Bearer Token)
* Token scoped per tenant & Salesforce org

### 3.2 Headers (Required)

```
Authorization: Bearer <access_token>
Content-Type: application/json
X-Tenant-Id: <tenant_id>
X-Org-Alias: <salesforce_org_alias>
```

---

## 4. Core API Endpoints

---

### 4.1 Create Test Data

**Endpoint**

```
POST /api/v1/data/create
```

**Purpose**
Creates Salesforce test data based on a business scenario using AI intelligence.

**Request Body**

```json
{
  "scenarioName": "CPQ Renewal – USD – Discount Approval",
  "environment": "UAT",
  "options": {
    "negativeData": false,
    "reuseExisting": true,
    "autoCleanup": true
  }
}
```

**Response (Success)**

```json
{
  "runId": "RUN-12345",
  "status": "SUCCESS",
  "createdRecords": {
    "Account": "001xx000003",
    "Opportunity": "006xx000004",
    "Quote": "0Q0xx000005"
  }
}
```

---

### 4.2 Validate Test Data

**Endpoint**

```
POST /api/v1/data/validate
```

**Purpose**
Validates whether required data for a scenario can be created in the target org without actually creating it.

**Request Body**

```json
{
  "scenarioName": "CPQ Renewal – USD – Discount Approval"
}
```

**Response**

```json
{
  "status": "VALID",
  "warnings": []
}
```

---

### 4.3 Replay Test Data

**Endpoint**

```
POST /api/v1/data/replay
```

**Purpose**
Recreates a previously generated dataset using a stored blueprint version.

**Request Body**

```json
{
  "runId": "RUN-12345"
}
```

---

### 4.4 Cleanup Test Data

**Endpoint**

```
POST /api/v1/data/cleanup
```

**Purpose**
Deletes test data created by a specific run or scenario.

**Request Body**

```json
{
  "runId": "RUN-12345"
}
```

---

### 4.5 List Available Scenarios

**Endpoint**

```
GET /api/v1/scenarios
```

**Response**

```json
{
  "scenarios": [
    "CPQ Renewal – USD",
    "New Business – Multi Currency",
    "Trial to Paid"
  ]
}
```

---

## 5. Error Handling

### 5.1 Error Response Format

```json
{
  "errorCode": "VALIDATION_RULE_FAILURE",
  "message": "Discount exceeds approval threshold",
  "suggestedAction": "Lower discount or generate approval data"
}
```

### 5.2 Common Error Codes

* AUTH_FAILED
* METADATA_MISSING
* VALIDATION_RULE_FAILURE
* PICKLIST_DEPENDENCY_ERROR
* PERMISSION_DENIED
* GOVERNOR_LIMIT_EXCEEDED

---

## 6. Idempotency & Retry Strategy

* Duplicate create requests with same payload return same `runId`
* Safe retries supported for transient failures

---

## 7. Automation Framework Usage Example

### Playwright (Node.js)

```js
const response = await request.post('/api/v1/data/create', {
  data: { scenarioName: 'CPQ Renewal – USD – Discount Approval' }
});
```

---

## 8. Security & Compliance

* All API calls logged
* No PII persisted
* Encrypted communication

---

## 9. Versioning Strategy

* URI-based versioning (`/v1`)
* Backward compatibility guaranteed per version

---

## 10. Next Documents After API Contract

1. Data Blueprint JSON Schema
2. AI Prompt Engineering Guide
3. MVP Sprint Plan

---

**Document Status:** Draft – Ready for Review
