# AI Data Builder for Salesforce Testing

## Data Blueprint JSON Schema Specification

---

## 1. Purpose

This document defines the **standard Data Blueprint JSON schema** used by the AI Data Builder platform. The blueprint represents a **complete, reproducible, scenario-based Salesforce test dataset**.

This schema is the **core foundation** that:

* Controls AI output
* Ensures repeatable data creation
* Enables replay, cleanup, and versioning
* Prevents AI hallucinations

---

## 2. Design Principles

* Salesforce-object–centric
* Order-aware (creation sequence)
* Relationship-safe
* Validation-friendly
* Environment-agnostic
* Version-controlled

---

## 3. High-Level Blueprint Structure

```json
{
  "metadata": {},
  "scenario": {},
  "objects": [],
  "execution": {},
  "lifecycle": {}
}
```

---

## 4. Metadata Section

### Purpose

Provides identification, traceability, and versioning.

```json
"metadata": {
  "blueprintId": "BP-CPQ-RENEWAL-001",
  "version": "1.0",
  "createdBy": "AI-DATA-BUILDER",
  "createdAt": "2025-01-01T10:00:00Z",
  "salesforceOrgType": "UAT",
  "tags": ["CPQ", "RENEWAL", "USD"]
}
```

---

## 5. Scenario Section

### Purpose

Describes the **business intent** of the data.

```json
"scenario": {
  "name": "CPQ Renewal – USD – Discount Approval",
  "description": "Renewal opportunity with discount approval flow",
  "currency": "USD",
  "testType": "Regression",
  "negativeCase": false
}
```

---

## 6. Objects Section (Core)

### Purpose

Defines Salesforce objects, creation order, fields, and relationships.

### Object Schema

```json
{
  "objectName": "Opportunity",
  "order": 2,
  "referenceId": "OPP_REF",
  "fields": {
    "Name": "AI Renewal Opportunity",
    "StageName": "Proposal",
    "Amount": 50000
  },
  "relationships": {
    "AccountId": "ACC_REF"
  }
}
```

### Multiple Objects Example

```json
"objects": [
  {
    "objectName": "Account",
    "order": 1,
    "referenceId": "ACC_REF",
    "fields": {
      "Name": "AI Test Account"
    }
  },
  {
    "objectName": "Opportunity",
    "order": 2,
    "referenceId": "OPP_REF",
    "fields": {
      "StageName": "Proposal",
      "CloseDate": "2025-12-31"
    },
    "relationships": {
      "AccountId": "ACC_REF"
    }
  }
]
```

---

## 7. Field Rules & Constraints (Optional)

```json
"fieldRules": {
  "Amount": {
    "min": 1000,
    "max": 100000,
    "strategy": "boundary"
  }
}
```

Used by AI to generate **edge and negative cases**.

---

## 8. Execution Section

### Purpose

Controls how Salesforce APIs execute the blueprint.

```json
"execution": {
  "apiType": "COMPOSITE",
  "retryOnFailure": true,
  "maxRetries": 2,
  "rollbackOnFailure": true
}
```

---

## 9. Lifecycle Section

### Purpose

Defines cleanup and expiry behavior.

```json
"lifecycle": {
  "autoCleanup": true,
  "cleanupAfterHours": 24,
  "cleanupTag": "AI_TEST_DATA"
}
```

---

## 10. Blueprint Validation Rules

* All objects must have `objectName` and `order`
* Orders must be sequential
* Reference IDs must be unique
* Relationships must reference valid `referenceId`
* Fields must exist in Salesforce metadata

---

## 11. Versioning Strategy

* Increment `version` on any schema or logic change
* Store immutable blueprints per run
* Support replay using blueprintId + version

---

## 12. Example Complete Blueprint

```json
{
  "metadata": {"blueprintId": "BP-001", "version": "1.0"},
  "scenario": {"name": "Simple Opportunity"},
  "objects": [
    {"objectName": "Account", "order": 1, "referenceId": "A1", "fields": {"Name": "Test Acc"}},
    {"objectName": "Opportunity", "order": 2, "referenceId": "O1", "fields": {"StageName": "Prospecting"}, "relationships": {"AccountId": "A1"}}
  ],
  "execution": {"apiType": "COMPOSITE"},
  "lifecycle": {"autoCleanup": true}
}
```

---

## 13. Next Documents After Blueprint Schema

1. AI Prompt Engineering Guide
2. MVP Sprint Plan
3. CI/CD Integration Guide

---

**Document Status:** Draft – Ready for Review
