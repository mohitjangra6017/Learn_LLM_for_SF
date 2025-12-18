# AI Data Builder for Salesforce Testing

## Customer Demo Flow & Pitch Deck Story

---

## 1. Purpose

This document defines a **clear, repeatable customer demo flow** and a **sales pitch storyline** for AI Data Builder. It helps founders, sales, and solutions engineers **consistently demonstrate value**, handle objections, and convert pilots into paid customers.

---

## 2. Target Audience

* Salesforce QA Leads
* Salesforce Dev Leads
* Release Managers
* SI Partners
* Enterprise Buyers

---

## 3. Core Value Proposition (One Line)

> **Create Salesforce test data in seconds—org-aware, scenario-based, reusable, and CI/CD-ready—without manual setup or flaky tests.**

---

## 4. Demo Success Criteria

* Audience understands the pain in < 60 seconds
* Live demo shows data created successfully
* Automation runs without manual data prep
* Clear differentiation vs existing tools

---

## 5. Demo Environment Preparation

### Prerequisites

* Salesforce UAT sandbox connected
* 2–3 preconfigured scenarios:

  * CPQ Renewal – USD – Discount Approval
  * New Business – Multi Currency
  * Negative Case – Approval Rejection
* CI pipeline or local Playwright project ready

---

## 6. End-to-End Demo Flow (15–20 Minutes)

### Step 1: Problem Framing (2 minutes)

Say:

* Manual test data creation is slow and fragile
* Existing tools don’t understand Salesforce rules
* CI failures often caused by bad data

Outcome: Audience agrees with the pain.

---

### Step 2: What Makes AI Data Builder Different (2 minutes)

Highlight:

* Org-aware (metadata, validations, flows)
* Scenario-based, not record-based
* Replayable & cleanup-safe
* Built for automation first

---

### Step 3: Live Data Creation Demo (5 minutes)

Action:

* Call `/data/create` with scenario name
* Show runId and created record IDs
* Open Salesforce and verify records exist

Talking points:

* No hard-coded IDs
* Respects validation & approvals

---

### Step 4: Automation Execution (4 minutes)

Action:

* Run Playwright / CI job
* Tests pass without manual data setup

Talking points:

* Parallel-safe
* CI/CD friendly

---

### Step 5: Replay & Cleanup (3 minutes)

Action:

* Replay same runId
* Trigger cleanup
* Show org is clean

Talking points:

* Deterministic testing
* Zero data pollution

---

### Step 6: Negative Case Demo (Optional – 3 minutes)

Action:

* Generate negative data scenario
* Show controlled failure

Value:

* Better defect detection

---

## 7. Pitch Deck Storyline (Slide-by-Slide)

### Slide 1: The Problem

* Salesforce testing blocked by test data

### Slide 2: Why Existing Tools Fail

* Generic data
* No org awareness
* Flaky automation

### Slide 3: The Solution

* AI Data Builder (Org-aware intelligence)

### Slide 4: How It Works

* Scenario → Blueprint → Execution → Cleanup

### Slide 5: Live Demo Screenshot

### Slide 6: Business Impact

* 60–80% time saved
* Stable CI/CD

### Slide 7: Security & Compliance

* OAuth, no PII, audit logs

### Slide 8: Pricing & Trial

* Easy entry, scalable pricing

### Slide 9: Roadmap

* Advanced AI, prod-safe cloning

### Slide 10: Call to Action

* Start pilot / free trial

---

## 8. Common Objections & Answers

**Q: Will this break our org rules?**
A: No, it reads metadata and validations first.

**Q: Is AI safe?**
A: Schema-first, retry-limited, audit logged.

**Q: How is this different from Test Data tools?**
A: We understand Salesforce business rules—not just fields.

---

## 9. Demo Checklist

* [ ] Org connected
* [ ] Scenarios configured
* [ ] CI pipeline ready
* [ ] Cleanup verified

---

## 10. Outcome

Audience should leave with:

* Clear understanding of value
* Confidence in security & stability
* Desire to start a pilot

---

**Document Status:** Sales & Demo Ready
