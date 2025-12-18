# AI Data Builder for Salesforce Testing 🚀

[![Status](https://img.shields.io/badge/Status-Production%20Ready-green.svg)]()
[![Version](https://img.shields.io/badge/Version-1.0.0-blue.svg)]()

An AI-powered platform for generating intelligent, org-aware test data for Salesforce. Built to accelerate QA testing with realistic, schema-compliant data that respects validation rules and picklist dependencies.

## ✨ Key Features

### 🤖 AI-Powered Data Generation
- **OpenAI/Gemini Integration** - Dual AI support with automatic fallback
- **Smart Blueprint Generation** - AI creates data blueprints from natural language prompts
- **Org-Aware Intelligence** - Respects validation rules, picklist dependencies, and field constraints
- **AI Error Correction** - Automatic retry with AI-based error analysis and correction

### 🔗 Salesforce Integration
- **Composite API** - Transactional safety for related records (all-or-nothing)
- **Bulk API 2.0** - Efficient creation of large datasets (>200 records)
- **Tooling API** - Fetches validation rules and automation info
- **Governor Limit Monitoring** - Respects and tracks API limits

### 📋 Test Data Management
- **Predefined Scenarios** - Ready-to-use test data patterns
- **Template System** - Save and reuse successful blueprints
- **Replay Functionality** - Recreate datasets using runId
- **TTL & Cleanup** - Automatic cleanup with configurable TTL

### 🛡️ Enterprise Ready
- **Rollback Support** - Transaction rollback on failures
- **Idempotent Requests** - Safe retry of API calls
- **Audit Logging** - Comprehensive operation tracking
- **Environment Detection** - Adapts to sandbox types

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│    Frontend     │────▶│    Backend      │────▶│   Salesforce    │
│  React + Vite   │     │    FastAPI      │     │    REST API     │
│  Tailwind CSS   │     │    Python       │     │   Bulk API      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
                               │
                               ▼
                        ┌─────────────────┐
                        │   AI Engine     │
                        │ OpenAI/Gemini   │
                        └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.9+
- Node.js 18+
- Salesforce Connected App (OAuth 2.0)
- OpenAI or Gemini API key

### Backend Setup

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your credentials

# Start the server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

### Environment Variables

```env
# Salesforce
SF_CLIENT_ID=your_connected_app_client_id
SF_CLIENT_SECRET=your_connected_app_secret
SF_REDIRECT_URI=http://localhost:8000/auth/callback
SF_LOGIN_URL=https://test.salesforce.com  # or https://login.salesforce.com

# AI (at least one required)
GEMINI_API_KEY=your_gemini_key
OPENAI_API_KEY=your_openai_key
```

## 📚 API Endpoints

### V1 API (Recommended)

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/v1/data/generate` | POST | Generate and execute blueprint |
| `/api/v1/data/replay` | POST | Replay previous execution |
| `/api/v1/scenarios` | GET | List predefined scenarios |
| `/api/v1/scenarios/{id}/execute` | POST | Execute a scenario |
| `/api/v1/limits` | GET | Get governor limits |
| `/api/v1/cache/stats` | GET | Get cache statistics |
| `/api/v1/audit` | GET | Get audit logs |

### Legacy Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/auth/login` | GET | Initiate OAuth flow |
| `/metadata/{object}` | GET | Get object metadata |
| `/blueprint/generate` | POST | Generate AI blueprint |
| `/execution/run` | POST | Execute blueprint |
| `/execution/jobs` | GET | List all jobs |
| `/template` | GET/POST | Manage templates |

## 🎯 Usage Examples

### Generate Data from Prompt

```bash
curl -X POST http://localhost:8000/blueprint/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt": "Create an Account with 2 Contacts", "primaryObject": "Account"}'
```

### Execute Predefined Scenario

```bash
curl -X POST http://localhost:8000/api/v1/scenarios/sales_opportunity_pipeline/execute \
  -H "Content-Type: application/json" \
  -d '{"scenario_id": "sales_opportunity_pipeline", "auto_cleanup_hours": 24}'
```

### Replay Previous Job

```bash
curl -X POST http://localhost:8000/api/v1/data/replay \
  -H "Content-Type: application/json" \
  -d '{"runId": "RUN-00001"}'
```

## 🧪 CI/CD Integration

### Playwright Example

```typescript
import { createTestDataFromScenario, cleanupTestData } from './test-data-setup';

test('should create test data', async () => {
  const testData = await createTestDataFromScenario({
    scenario_id: 'basic_account_contact'
  });
  
  expect(testData.status).toBe('COMPLETED');
  
  // Use testData.created_records in your test
  
  // Cleanup after test
  await cleanupTestData(testData.job_id);
});
```

### Cypress Example

```typescript
cy.createTestDataFromScenario({
  scenario_id: 'sales_opportunity_pipeline'
}).then((testData) => {
  const account = testData.created_records.find(r => r.type === 'Account');
  cy.visit(`${salesforceUrl}/${account.id}`);
  // Continue with test...
});
```

See `/examples` directory for complete integration examples.

## 📊 Predefined Scenarios

| Scenario ID | Description |
|-------------|-------------|
| `basic_account_contact` | Account with one Contact |
| `sales_opportunity_pipeline` | Full sales pipeline (Account, Contact, Opportunity) |
| `lead_batch` | Batch of 10 Leads |
| `case_hierarchy` | Case with Account and Contact |
| `campaign_with_members` | Campaign with Lead members |
| `bulk_accounts` | 100 Accounts for performance testing |
| `negative_test_data` | Edge cases and boundary values |

## 🔧 Configuration

### Bulk API Threshold
Records >= 200 automatically use Bulk API:
```python
# In execution_service.py
use_bulk_threshold: int = 200
```

### Retry Configuration
```python
max_retries = 3
base_retry_delay = 1  # seconds
max_retry_delay = 30  # seconds
```

### Cache TTL
```python
DEFAULT_TTL = 3600      # 1 hour for metadata
VALIDATION_RULES_TTL = 1800  # 30 min for rules
LIMITS_TTL = 300        # 5 min for limits
```

## 🛡️ Security

- **OAuth 2.0** - Secure Salesforce authentication
- **Token Encryption** - Tokens encrypted at rest
- **Tenant Isolation** - Data isolated per org
- **Audit Trail** - All operations logged
- **PII Protection** - No sensitive data stored

## 📈 Monitoring

- **Audit Logs** - `/api/v1/audit`
- **Cache Stats** - `/api/v1/cache/stats`
- **Governor Limits** - `/api/v1/limits`
- **Job Logs** - `/execution/{job_id}/logs`

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

MIT License - See LICENSE file for details.

## 📞 Support

For issues and feature requests, please use the GitHub Issues page.

---

**Built with ❤️ for Salesforce Testing Automation**
