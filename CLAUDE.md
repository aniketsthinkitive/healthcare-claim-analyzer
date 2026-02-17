# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Django-based healthcare claim validation and submission service. Validates claims against rule-based and AI-powered checks before submission to ClaimMD clearinghouse. Uses CMS-1500 / 837P claim structure. Python 3.11+, Django 5.x.

## Commands

```bash
# Dev server
python manage.py runserver

# Tests (uses config.settings.test — in-memory SQLite, eager Celery)
pytest                                  # all tests
pytest tests/test_validators/           # validator tests only
pytest tests/test_validators/test_npi.py::TestNPIValidator::test_valid_npi_passes  # single test
pytest -x                               # stop on first failure

# Linting & type checking
ruff check .                            # lint (rules: E, F, I, N, W, UP)
ruff format .                           # format
mypy claim_analyzer/                    # type check (django-stubs)

# Celery
celery -A config worker -l info         # worker
celery -A config beat -l info           # beat scheduler

# MCP server
python -m mcp_server

# Migrations
python manage.py makemigrations
python manage.py migrate
```

## Architecture

**Service Layer Pattern**: Views are thin dispatchers. Business logic lives in `claim_analyzer/services/`. Never put logic in views or models.

**Validation Pipeline** (`claim_analyzer/validators/`):
- Two-phase execution: rule-based validators run first, AI validators run second (skipped if rule-based fails, configurable via `skip_ai_on_rule_failure`)
- `BaseValidator.validate(claim) -> ValidatorOutput` — validators are stateless and must not modify the claim
- `ValidatorOutput` contains `Finding` objects with code, message, severity, field_name, suggestion
- `ValidatorRegistry` loads validators lazily by dotted path from `CLAIM_ANALYZER_VALIDATION_PIPELINE` setting
- `ValidationPipeline.run(claim) -> PipelineResult` aggregates all outputs
- `ValidationService` orchestrates: prefetches claim lines, builds pipeline from registry, runs it, persists `ValidationResult`/`ValidationFinding` to DB, updates claim status

**Adding a new validator**: Subclass `BaseValidator` from `claim_analyzer/validators/base.py`, implement `validate(claim)`, use `self._make_output(findings)` to build output. Add the dotted class path to `CLAIM_ANALYZER_VALIDATION_PIPELINE` (rule-based) or `CLAIM_ANALYZER_AI_VALIDATION_PIPELINE` (AI) in settings.

**App-level settings** (`claim_analyzer/conf.py`): `ClaimAnalyzerSettings` reads `CLAIM_ANALYZER_*` prefixed Django settings with defaults. Access via `from claim_analyzer.conf import app_settings`.

**Integrations**:
- `integrations/claimmd/` — httpx-based client for ClaimMD REST API (upload, eligibility, polling, appeals). Has its own rate limiter and exception hierarchy (`ClaimMDError`, `ClaimMDAuthError`, `ClaimMDRateLimitError`).
- `integrations/claude/` — Anthropic SDK wrapper for AI validation. Uses tool-use pattern. `ClaimDeidentifier` strips all 18 HIPAA identifiers before any API call. `PromptTemplates` defines system prompts and tools. `ResponseParser` handles structured output.

**Celery Tasks** (`claim_analyzer/tasks/`): validation, submission, eligibility, polling (every 5 min), analytics (daily at 2am). Tasks use `acks_late=True` and `reject_on_worker_lost=True` for reliability.

**Models**: All models inherit `TimeStampedModel` (UUID pk, created_at, updated_at). Domain models: Claim/ClaimLine, ValidationResult/ValidationFinding, SubmissionBatch, RejectionHistory/RejectionPattern, EligibilityCheck, AuditLog. Claim status lifecycle defined in `ClaimStatus` enum in `constants.py`.

**MCP Server** (`mcp_server/`): Standalone stdio server exposing tools to Claude Code — validate_claim, check_eligibility, lookup_icd10, lookup_npi, analyze_rejection, get_rejection_stats, list_validators.

## HIPAA / PHI Rules

- **NEVER** send raw PHI to Claude API — always use `ClaimDeidentifier` first
- **NEVER** log patient names, SSNs, member IDs, or DOBs
- All PHI model fields must use `EncryptedCharField` from django-encrypted-model-fields
- `PHIFilterMiddleware` scrubs SSN/DOB patterns from exception messages
- `AuditLog` entries are immutable (no update/delete)

## Testing Conventions

- Tests use `pytest-django` with `config.settings.test` (in-memory SQLite, eager Celery, fixed encryption key)
- Test factories in `tests/factories.py` using factory_boy — `ClaimFactory`, `ClaimLineFactory`, `ValidClaimFactory`, `InvalidNPIClaimFactory`
- Valid Luhn NPI for tests: `1234567893`; invalid: `1234567890`
- Tests are `@pytest.mark.django_db` decorated classes with `setup_method`

## Code Style

- ruff with `line-length = 100`, target Python 3.11
- Constants/enums in `claim_analyzer/constants.py` as Django `TextChoices`
- One model file per domain in `claim_analyzer/models/`, re-exported from `__init__.py`
- Settings split: `config/settings/{base,development,test,production}.py`, uses `django-environ`

## Environment Setup

1. Copy `.env.example` to `.env` and fill in values
2. Rule-based validation works without any API keys
3. AI validation requires `CLAUDE_API_KEY`
4. ClaimMD submission requires `CLAIMMD_ACCOUNT_KEY`
5. `FIELD_ENCRYPTION_KEY` required for PHI encryption — generate with: `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`
