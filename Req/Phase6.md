# AI Data Builder for Salesforce Testing

## AI Prompt Engineering Guide

---

## 1. Purpose

This document defines the **prompt engineering standards, templates, and guardrails** used by the AI Data Builder platform. Its goal is to ensure **accurate, deterministic, org-aware, and repeatable AI behavior** while generating Salesforce test data.

This guide is critical to:

* Prevent AI hallucinations
* Ensure Salesforce rule compliance
* Enable auto-correction on failures
* Maintain consistent outputs across environments

---

## 2. AI Design Principles

* **Schema-first prompting** (AI must obey Data Blueprint JSON schema)
* **Context-rich, instruction-light** prompts
* **Deterministic output format** (JSON only)
* **Fail-correct-retry loop**
* **No assumptions beyond provided metadata**

---

## 3. Prompt Categories

The platform uses **four primary prompt types**:

1. Scenario Understanding Prompt
2. Data Blueprint Generation Prompt
3. Error Diagnosis & Correction Prompt
4. Optimization / Edge Case Prompt

---

## 4. Scenario Understanding Prompt

### Purpose

Convert business intent into a **structured testing scenario**.

### Inputs

* User scenario name
* Test type (Smoke / Sanity / Regression)
* Environment
* Org metadata summary

### Template

```
You are a Salesforce test data expert.

Understand the following business scenario and summarize:
- Objects involved
- Relationships
- Key business rules
- Approval or validation dependencies

Scenario:
"{{SCENARIO_NAME}}"

Respond in JSON with keys:
objects, relationships, constraints
```

---

## 5. Data Blueprint Generation Prompt

### Purpose

Generate a **valid Data Blueprint JSON** that follows the defined schema.

### Inputs

* Scenario summary
* Salesforce metadata
* Validation rules
* Picklist values
* Environment constraints

### Template

```
You are generating Salesforce test data.

Rules:
- Follow the provided JSON schema strictly
- Ensure all validation rules are satisfied
- Respect picklist dependencies
- Maintain correct object creation order

Context:
{{ORG_METADATA}}
{{SCENARIO_SUMMARY}}

Output ONLY valid JSON matching the Data Blueprint schema.
```

---

## 6. Error Diagnosis & Auto-Correction Prompt

### Purpose

Analyze Salesforce errors and auto-correct data.

### Trigger

* Validation failures
* Picklist dependency errors
* Permission errors

### Template

```
A Salesforce data creation error occurred.

Error Message:
{{SALESFORCE_ERROR}}

Original Data Blueprint:
{{BLUEPRINT_JSON}}

Instructions:
- Identify root cause
- Modify only the minimum required fields
- Preserve schema and relationships

Return corrected Data Blueprint JSON only.
```

---

## 7. Negative & Edge Case Generation Prompt

### Purpose

Intentionally generate **boundary and failure data**.

### Template

```
Generate a NEGATIVE test data blueprint.

Rules:
- Target boundary conditions
- Violate one business rule intentionally
- Keep all other data valid

Scenario:
{{SCENARIO_NAME}}

Return JSON blueprint only.
```

---

## 8. Guardrails & Validation Rules

### Enforced Programmatically

* JSON schema validation
* Field existence check
* Max retry count (default: 2)
* Token limits

### AI Constraints

* No free text
* No assumptions
* No schema deviation

---

## 9. Retry Strategy

1. Initial generation
2. Salesforce execution
3. If failure → Error correction prompt
4. Retry execution
5. Fail-fast with explanation if unrecoverable

---

## 10. Prompt Versioning Strategy

* Version prompts alongside code
* Track prompt ID in execution logs
* Rollback prompts if regression occurs

---

## 11. Logging & Explainability

Each AI execution logs:

* Prompt ID
* Input context
* Output blueprint version
* Corrections applied

This supports auditability and debugging.

---

## 12. Security & Compliance

* No PII in prompts
* Mask sensitive metadata
* Tenant-isolated prompt context

---

## 13. Success Metrics

* First-pass data creation success rate > 90%
* Retry success rate > 95%
* Zero malformed blueprints

---

## 14. Next Documents After Prompt Guide

1. MVP Sprint Plan & Timeline
2. CI/CD Integration Guide
3. User Onboarding Guide

---

**Document Status:** Draft – Ready for Review
