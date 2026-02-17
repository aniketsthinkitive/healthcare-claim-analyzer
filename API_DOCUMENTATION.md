# Healthcare Claim Analyzer — Project Documentation

## 1. Project Overview

The **Healthcare Claim Analyzer** is a Django REST API service that validates healthcare insurance claims against rule-based and AI-powered checks before submitting them to the **ClaimMD** clearinghouse. It follows the CMS-1500 / 837P claim standard used across the US healthcare billing industry.

### Key Capabilities

| Feature | Description |
|---|---|
| **Claim Management** | Full CRUD for healthcare claims with nested service lines |
| **Validation Pipeline** | 8 rule-based validators + 3 AI-powered validators run in sequence |
| **ClaimMD Submission** | Batch submission to ClaimMD clearinghouse with status polling |
| **Eligibility Verification** | Real-time patient eligibility checks via ClaimMD |
| **Rejection Analytics** | Tracks payer rejections, identifies patterns, measures trends |
| **HIPAA Compliance** | PHI encryption at rest, de-identification before AI calls, audit logging |
| **MCP Server** | Exposes validation tools to Claude Code for AI-assisted billing workflows |

### Tech Stack

- **Backend**: Python 3.11+, Django 5.x, Django REST Framework
- **Task Queue**: Celery + Redis
- **Database**: PostgreSQL (SQLite for development)
- **External APIs**: ClaimMD (clearinghouse), Anthropic Claude (AI validation)
- **PHI Encryption**: django-encrypted-model-fields (Fernet)

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────┐
│                     REST API Layer                       │
│              /api/v1/claims/  (DRF ViewSet)             │
│           /api/v1/analytics/  (DRF APIViews)            │
└──────────────┬──────────────────────┬───────────────────┘
               │                      │
    ┌──────────▼──────────┐  ┌────────▼─────────┐
    │  Service Layer      │  │  Celery Tasks     │
    │  - ValidationService│  │  - validate       │
    │  - SubmissionService│  │  - submit          │
    │  - EligibilityServ. │  │  - poll_status     │
    │  - AnalyticsService │  │  - analytics       │
    └──────────┬──────────┘  └────────┬──────────┘
               │                      │
    ┌──────────▼──────────────────────▼──────────┐
    │           Validation Pipeline               │
    │  Phase 1: Rule-Based Validators (8)        │
    │  Phase 2: AI-Powered Validators (3)        │
    └──────────┬──────────────────────┬──────────┘
               │                      │
    ┌──────────▼──────────┐  ┌────────▼──────────┐
    │   ClaimMD Client    │  │  Claude AI Client  │
    │   (httpx + rate     │  │  (Anthropic SDK +  │
    │    limiter)         │  │   de-identifier)   │
    └─────────────────────┘  └───────────────────┘
```

### Validation Pipeline

Claims go through a two-phase validation pipeline:

**Phase 1 — Rule-Based Validators** (no API keys needed):

| Validator | What It Checks |
|---|---|
| CompletenessValidator | Required fields are present |
| NPIValidator | NPI format + Luhn check-digit |
| SubscriberIDValidator | Subscriber/Member ID format |
| DemographicsValidator | Patient demographics (DOB, gender, etc.) |
| CodingValidator | ICD-10 and CPT/HCPCS code formats |
| MonetaryValidator | Charge amounts, line totals vs claim total |
| DuplicateValidator | Duplicate claim detection |
| TimelyFilingValidator | Filing deadline checks by payer |

**Phase 2 — AI-Powered Validators** (requires `CLAUDE_API_KEY`):

| Validator | What It Checks |
|---|---|
| CodeValidationAI | Diagnosis-to-procedure medical appropriateness |
| CoverageCheckAI | Payer coverage likelihood analysis |
| PriorAuthAI | Prior authorization requirement assessment |

AI validators only run if all rule-based validators pass.

### Claim Status Lifecycle

```
draft → validating → validated → submitting → submitted → acknowledged → accepted/paid
                   ↘ validation_failed                    ↘ rejected → appealing
```

---

## 3. API Reference

**Base URL**: `http://127.0.0.1:8000/api/v1/`

> All endpoints require a trailing slash (`/`).
> Pagination: 50 items per page (configurable).

---

### 3.1 Claims CRUD

#### List Claims

```
GET /api/v1/claims/
```

**Query Filters**:

| Parameter | Type | Example |
|---|---|---|
| `status` | string | `?status=validated` |
| `payer_id` | string | `?payer_id=00431` |
| `billing_provider_npi` | string | `?billing_provider_npi=1234567893` |
| `source_system` | string | `?source_system=ehr_prod` |
| `claim_type` | string | `?claim_type=837P` |
| `created_after` | datetime | `?created_after=2026-01-01T00:00:00Z` |
| `created_before` | datetime | `?created_before=2026-02-01T00:00:00Z` |

**Example**:
```bash
curl -s http://127.0.0.1:8000/api/v1/claims/?status=validated
```

**Response**:
```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "65ba32e1-127d-4050-b969-d35e5212d82e",
      "patient_control_number": "TEST-001",
      "status": "validated",
      "claim_type": "837P",
      "payer_id": "00431",
      "billing_provider_npi": "1234567893",
      "total_charge_amount": "150.00",
      "diagnosis_codes": [{"code": "M54.5", "description": "Low back pain"}],
      "lines": [
        {
          "line_number": 1,
          "procedure_code": "99213",
          "charge_amount": "150.00",
          "diagnosis_pointers": [1]
        }
      ],
      "created_at": "2026-02-16T08:50:21.303390Z",
      "updated_at": "2026-02-16T08:50:36.334578Z"
    }
  ]
}
```

---

#### Create Claim

```
POST /api/v1/claims/
Content-Type: application/json
```

**Request Body**:
```json
{
  "patient_control_number": "CLAIM-2026-0001",
  "subscriber_id": "MEM123456789",
  "subscriber_first_name": "John",
  "subscriber_last_name": "Doe",
  "subscriber_dob": "1980-01-15",
  "subscriber_gender": "M",
  "subscriber_city": "Springfield",
  "subscriber_state": "IL",
  "subscriber_zip": "62704",
  "patient_relationship": "18",
  "payer_id": "00431",
  "payer_name": "United Healthcare",
  "group_number": "GRP-100",
  "billing_provider_npi": "1234567893",
  "billing_provider_tax_id": "123456789",
  "billing_provider_name": "Springfield Medical Group",
  "billing_provider_taxonomy": "208D00000X",
  "total_charge_amount": "350.00",
  "facility_code": "11",
  "service_date_from": "2026-02-10",
  "service_date_to": "2026-02-10",
  "diagnosis_codes": [
    {"code": "M54.5", "description": "Low back pain"},
    {"code": "M54.2", "description": "Cervicalgia"}
  ],
  "lines": [
    {
      "line_number": 1,
      "procedure_code": "99213",
      "diagnosis_pointers": [1],
      "charge_amount": "150.00",
      "unit_count": "1.00",
      "service_date_from": "2026-02-10"
    },
    {
      "line_number": 2,
      "procedure_code": "97110",
      "modifier_1": "GP",
      "diagnosis_pointers": [1, 2],
      "charge_amount": "200.00",
      "unit_count": "2.00",
      "service_date_from": "2026-02-10"
    }
  ]
}
```

**Response** (`201 Created`):
```json
{
  "id": "a1b2c3d4-...",
  "patient_control_number": "CLAIM-2026-0001",
  "status": "draft",
  "...": "..."
}
```

---

#### Get Claim Detail

```
GET /api/v1/claims/{id}/
```

Returns full claim with latest validation result attached.

---

#### Update Claim

```
PUT /api/v1/claims/{id}/
Content-Type: application/json
```

Send full claim body. Lines are replaced entirely on update.

---

#### Delete Claim

```
DELETE /api/v1/claims/{id}/
```

---

### 3.2 Validation

#### Validate a Claim (Synchronous)

```
POST /api/v1/claims/{id}/validate/
Content-Type: application/json
```

**Request Body**:
```json
{
  "async": false,
  "include_ai": false
}
```

| Field | Type | Default | Description |
|---|---|---|---|
| `async` | boolean | `true` | `false` = wait for result; `true` = queue via Celery |
| `include_ai` | boolean | `false` | Enable AI-powered validators (needs `CLAUDE_API_KEY`) |

**Response** (synchronous, `200 OK`):
```json
{
  "is_valid": false,
  "total_errors": 2,
  "total_warnings": 0,
  "findings": [
    {
      "code": "NPI_CHECKDIGIT_FAIL",
      "severity": "error",
      "message": "Billing NPI '1234567890' fails Luhn check-digit validation",
      "suggestion": "Verify NPI at https://npiregistry.cms.hhs.gov/",
      "field_name": "billing_provider_npi",
      "line_number": null
    },
    {
      "code": "ICD10_FORMAT_INVALID",
      "severity": "error",
      "message": "Diagnosis code 'ZZZZ' does not match ICD-10-CM format",
      "suggestion": "",
      "field_name": "diagnosis_codes",
      "line_number": null
    }
  ]
}
```

**Response** (async, `202 Accepted`):
```json
{
  "task_id": "d4e5f6a7-...",
  "status": "queued"
}
```

---

#### Batch Validate

```
POST /api/v1/claims/batch-validate/
Content-Type: application/json
```

```json
{
  "claim_ids": ["uuid-1", "uuid-2", "uuid-3"],
  "include_ai": false
}
```

**Response** (`202 Accepted`):
```json
{
  "task_ids": ["task-1", "task-2", "task-3"],
  "count": 3,
  "status": "queued"
}
```

---

#### Get Validation History

```
GET /api/v1/claims/{id}/validations/
```

Returns all past validation runs for a claim with full findings.

---

### 3.3 Submission

#### Submit a Claim to ClaimMD

```
POST /api/v1/claims/{id}/submit/
```

> Claim must be in `validated` or `revalidated` status. Requires `CLAIMMD_ACCOUNT_KEY`.

**Response** (`202 Accepted`):
```json
{
  "task_id": "...",
  "status": "queued"
}
```

**Error** (`400 Bad Request`):
```json
{
  "error": "Claim status 'draft' is not submittable. Run validation first."
}
```

---

#### Batch Submit

```
POST /api/v1/claims/batch-submit/
Content-Type: application/json
```

```json
{
  "claim_ids": ["uuid-1", "uuid-2"]
}
```

---

### 3.4 Eligibility Check

```
POST /api/v1/claims/{id}/eligibility/
```

> Requires `CLAIMMD_ACCOUNT_KEY`. Checks patient eligibility with the payer.

---

### 3.5 Analytics

#### Rejection Summary

```
GET /api/v1/analytics/rejection-summary/?days=30
```

```json
{
  "period_days": 30,
  "total_claims_submitted": 150,
  "total_rejections": 12,
  "rejection_rate": 8.0,
  "by_category": [
    {"rejection_category": "CODING", "count": 5},
    {"rejection_category": "ELIGIBILITY", "count": 4},
    {"rejection_category": "DEMOGRAPHICS", "count": 3}
  ]
}
```

#### Rejection Trends (Weekly)

```
GET /api/v1/analytics/rejection-trends/?days=90
```

#### Validator Effectiveness

```
GET /api/v1/analytics/validator-effectiveness/?days=30
```

#### Top Rejections

```
GET /api/v1/analytics/top-rejections/?days=30&limit=10
```

```json
{
  "top_rejections": [
    {
      "rejection_code": "29",
      "rejection_reason": "The time limit for filing has expired",
      "rejection_category": "TIMELY_FILING",
      "count": 5
    }
  ],
  "period_days": 30
}
```

---

## 4. Common Validation Error Codes

| Code | Severity | Meaning |
|---|---|---|
| `MISSING_REQUIRED_FIELD` | error | A required claim field is empty |
| `NPI_FORMAT_INVALID` | error | NPI is not 10 digits |
| `NPI_CHECKDIGIT_FAIL` | error | NPI fails Luhn algorithm |
| `SUBSCRIBER_ID_INVALID` | error | Member ID missing or too short |
| `ICD10_FORMAT_INVALID` | error | Diagnosis code doesn't match ICD-10-CM |
| `CPT_FORMAT_INVALID` | error | Procedure code format invalid |
| `CHARGE_MISMATCH` | error | Line charges don't sum to claim total |
| `DUPLICATE_CLAIM` | error | Matching claim already exists |
| `FILING_DEADLINE_PASSED` | error | Payer filing deadline exceeded |
| `FILING_DEADLINE_APPROACHING` | warning | Filing deadline is near |

---

## 5. Testing Results

Tested locally on `http://127.0.0.1:8000` (development server, SQLite database).

### Test 1: Create Valid Claim + Validate

**Input**: Claim with valid NPI (`1234567893`), valid ICD-10 (`M54.5`), matching charges.

**Result**: `is_valid: true`, 0 errors, 1 warning (filing deadline approaching).

### Test 2: Create Invalid Claim + Validate

**Input**: Claim with invalid NPI (`1234567890`), invalid ICD-10 (`ZZZZ`).

**Result**: `is_valid: false`, errors returned for `NPI_CHECKDIGIT_FAIL` and `ICD10_FORMAT_INVALID`.

### Test 3: List / Filter Claims

**Result**: All created claims returned with correct status (`draft`, `validated`, `validation_failed`).

### Test 4: Analytics Endpoints

**Result**: All 4 analytics endpoints respond correctly. Empty results expected (no ClaimMD submissions in local testing).

---

## 6. Environment Requirements

| Variable | Required For | Description |
|---|---|---|
| `DJANGO_SECRET_KEY` | All | Django secret key |
| `DATABASE_URL` | All | PostgreSQL connection string (defaults to SQLite) |
| `REDIS_URL` | Async tasks | Celery broker URL |
| `FIELD_ENCRYPTION_KEY` | All | Fernet key for PHI encryption at rest |
| `CLAUDE_API_KEY` | AI validation | Anthropic API key |
| `CLAIMMD_ACCOUNT_KEY` | Submission + eligibility | ClaimMD account key |

> Rule-based validation works fully without any external API keys.

---

## 7. What's Next

- **Production deployment**: Switch to PostgreSQL, configure Redis, run Celery workers
- **ClaimMD integration testing**: Connect with ClaimMD sandbox using a test account key
- **AI validation testing**: Add `CLAUDE_API_KEY` to enable coding/coverage/prior-auth AI checks
- **Authentication**: Enable `HasPHIAccess` permission class for production endpoints
- **Monitoring**: Celery beat already schedules status polling (every 5 min) and rejection analytics (daily at 2am)
