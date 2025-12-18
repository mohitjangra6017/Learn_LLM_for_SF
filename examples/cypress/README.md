# Cypress Integration Examples - Task #33

This directory contains examples for integrating AI Data Builder with Cypress tests.

## Setup

1. Install dependencies:
```bash
npm install
```

2. Configure environment:
```bash
cp cypress.env.json.example cypress.env.json
# Edit cypress.env.json with your API endpoint
```

3. Run tests:
```bash
npx cypress run
# or
npx cypress open
```

## Files

- `support/test-data.ts` - Custom commands for test data management
- `e2e/example.cy.ts` - Example Cypress test using AI Data Builder
- `cypress.config.ts` - Cypress configuration

