# AI Data Builder for Salesforce Testing

## Day‑1 Execution & Development Checklist

---

## 1. Purpose

This document is a **hands‑on execution checklist** for Day‑1 development. It ensures the team can go from **documentation → working code → first demo** with zero confusion.

Target outcome:

> 🎯 *A working end‑to‑end POC in 7 days*

---

## 2. Day‑1 Success Definition

By the end of Day‑1:

* Repo is created
* Local environment is running
* Salesforce org is connected
* First API endpoint responds
* Team alignment is complete

---

## 3. Repository & Project Setup (Day‑1 Morning)

### 3.1 Repo Structure (Recommended)

```
ai-data-builder/
├── backend/
│   ├── api/
│   ├── services/
│   ├── salesforce/
│   ├── ai/
│   ├── auth/
│   └── utils/
├── docs/
├── scripts/
├── .env.example
└── README.md
```

---

### 3.2 Tech Stack Lock

* Backend: Node.js (NestJS) **or** Python (FastAPI)
* AI: OpenAI / Azure OpenAI
* DB: PostgreSQL
* Cache: Redis (optional)
* Auth: OAuth 2.0
* CI: GitHub Actions

👉 **Decision must be frozen today**

---

## 4. Salesforce Setup (Day‑1 Afternoon)

### 4.1 Salesforce Org Prep

* Choose UAT / Dev Sandbox
* Create Connected App
* Enable OAuth scopes:

  * API
  * Refresh Token
* Generate client ID & secret

---

### 4.2 Validate Salesforce Access

Checklist:

* REST API access works
* Describe call succeeds
* Metadata API reachable

---

## 5. Environment Configuration

Create `.env` file:

```
SALESFORCE_CLIENT_ID=
SALESFORCE_CLIENT_SECRET=
SALESFORCE_USERNAME=
SALESFORCE_PASSWORD=
AI_PROVIDER_KEY=
DATABASE_URL=
```

---

## 6. Day‑1 API Implementation (Must Do)

### Endpoint to Build First

```
POST /api/v1/data/create
```

### Day‑1 Scope

* Accept scenario name
* Return mock runId
* Log request

⚠️ No AI logic yet — focus on pipeline

---

## 7. Salesforce Integration – First Win

Implement:

* Describe Global Objects
* Fetch fields for 1 object (Account)

Output:

* Console log metadata

🎯 **Goal:** prove Salesforce connectivity

---

## 8. AI Integration – Minimal POC (Day‑2 Prep)

Prepare:

* Hard‑coded prompt
* Hard‑coded blueprint JSON

Do NOT optimize yet

---

## 9. Logging & Error Handling (Basic)

* Request logging
* Error wrapper
* Correlation ID (runId)

---

## 10. Team Alignment Checklist (Critical)

* [ ] BRD reviewed
* [ ] TDD reviewed
* [ ] API contract reviewed
* [ ] Blueprint schema reviewed
* [ ] Sprint plan accepted

---

## 11. 7‑Day Execution Plan (High Level)

| Day   | Goal                             |
| ----- | -------------------------------- |
| Day‑1 | Repo + Salesforce + API skeleton |
| Day‑2 | Metadata reader                  |
| Day‑3 | AI blueprint generation          |
| Day‑4 | Data execution                   |
| Day‑5 | Cleanup & replay                 |
| Day‑6 | CI/CD integration                |
| Day‑7 | Demo ready                       |

---

## 12. First Demo Criteria

Demo must show:

* API call
* Data created in Salesforce
* Cleanup executed

---

## 13. Common Day‑1 Pitfalls

❌ Over‑engineering
❌ Perfect prompts
❌ UI work

✅ Focus on plumbing

---

## 14. Final Instruction

> **Do not skip Day‑1 fundamentals.**
> Speed comes from a clean base, not AI magic.

---

**Document Status:** Execution Ready
