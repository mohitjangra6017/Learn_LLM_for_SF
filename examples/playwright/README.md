# Playwright Integration Examples - Task #33

This directory contains examples for integrating AI Data Builder with Playwright tests.

## Setup

1. Install dependencies:
```bash
npm install
npx playwright install
```

2. Configure environment:
```bash
cp .env.example .env
# Edit .env with your API endpoint
```

3. Run tests:
```bash
npx playwright test
```

## Files

- `test-data-setup.ts` - Utility functions for creating test data
- `example.spec.ts` - Example Playwright test using AI Data Builder
- `playwright.config.ts` - Playwright configuration

