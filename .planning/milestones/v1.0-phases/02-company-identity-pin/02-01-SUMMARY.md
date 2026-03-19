---
phase: 02-company-identity-pin
plan: 01
subsystem: identity
tags: [litellm, pydantic, chromadb, sqlite, python]

# Dependency graph
requires:
  - phase: 01-document-ingestion
    provides: ChromaDB internal_docs collection with ingested chunks (get_or_create_internal_docs_collection)
provides:
  - CompanyIdentity Pydantic v2 model with field-level validators
  - IdentityVersion dataclass for SQLite row representation
  - IdentityStatus enum (SUCCESS, NO_DOCUMENTS, LLM_ERROR, VALIDATION_ERROR, NOT_FOUND)
  - IdentityResult dataclass mirroring IngestResult pattern
  - generate_identity() stateless function — queries ChromaDB, calls LiteLLM, returns typed result
  - load_llm_config() and validate_llm_config() for env-var + file config pattern
  - IDENTITY_DB_PATH and CONFIG_PATH constants in config.py
affects: [03-sdk-contracts, 06-prompt-templates, 08-fastapi-backend]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - IdentityResult dataclass with IdentityStatus enum (mirrors IngestResult/IngestStatus)
    - litellm.completion with response_format=json_object + CompanyIdentity.model_validate for safe multi-provider JSON parse
    - load_llm_config() env-var override pattern (LLM_PROVIDER, LLM_MODEL, provider-specific API key vars)
    - validate_llm_config() with ollama api_key='ollama' fallback for local providers
    - _build_model_string() returns 'model' for openai, 'provider/model' for others
    - collection.get(include=['documents'], limit=50) for chunk sampling

key-files:
  created:
    - src/business_generator/identity/__init__.py
    - src/business_generator/identity/models.py
    - src/business_generator/identity/pipeline.py
    - src/business_generator/identity/generator.py
    - tests/test_identity_generator.py
  modified:
    - src/business_generator/config.py
    - tests/conftest.py

key-decisions:
  - "generate_identity() is stateless — no SQLite writes; persistence handled by identity/store.py in plan 02-02"
  - "Ollama api_key defaults to 'ollama' string in validate_llm_config() — LiteLLM requires non-None api_key even for local providers"
  - "_build_model_string() keeps OpenAI model as-is; all other providers use provider/model LiteLLM format"
  - "collection.get(limit=50) uses insertion-order sampling — deterministic and testable; spread sampling deferred to Wave 2"
  - "json.JSONDecodeError and pydantic.ValidationError both map to VALIDATION_ERROR; all other exceptions map to LLM_ERROR"

patterns-established:
  - "Pattern: IdentityResult/IdentityStatus mirrors IngestResult/IngestStatus — consistent return types across all identity operations"
  - "Pattern: conftest mock_llm_response() helper (not fixture) returns MagicMock with choices[0].message.content = json.dumps(d)"
  - "Pattern: populated_chroma fixture provides EphemeralClient collection with 3 pre-seeded chunks for generator tests"
  - "Pattern: tmp_identity_db fixture monkeypatches identity.store._conn to None for SQLite test isolation"

requirements-completed: [IDENTITY-01]

# Metrics
duration: 3min
completed: 2026-03-15
---

# Phase 2 Plan 1: Company Identity Contracts and Generator Summary

**CompanyIdentity Pydantic v2 model and stateless generate_identity() via LiteLLM + ChromaDB, satisfying IDENTITY-01 across all four result paths**

## Performance

- **Duration:** 3 min
- **Started:** 2026-03-15T11:46:41Z
- **Completed:** 2026-03-15T11:49:31Z
- **Tasks:** 2 (Task 1: contracts + test stubs RED; Task 2: generator implementation GREEN)
- **Files modified:** 7

## Accomplishments

- CompanyIdentity Pydantic v2 model with field_validator on all three list fields and IdentityVersion dataclass for SQLite rows
- IdentityStatus enum and IdentityResult dataclass mirroring Phase 1 IngestResult/IngestStatus pattern
- generate_identity() stateless function handling all four result paths: SUCCESS, NO_DOCUMENTS, LLM_ERROR, VALIDATION_ERROR
- load_llm_config() + validate_llm_config() with env-var override and Ollama api_key fallback
- All 4 IDENTITY-01 tests pass; full test suite remains green (35/35)

## Task Commits

Each task was committed atomically:

1. **Task 1: Wave 0 contracts, path constants, and test stubs** - `f339739` (test)
2. **Task 2: Identity generator with LiteLLM and ChromaDB** - `2d24287` (feat)

_Note: TDD tasks have RED (test) then GREEN (feat) commits_

## Files Created/Modified

- `src/business_generator/identity/__init__.py` - Empty module marker for identity package
- `src/business_generator/identity/models.py` - CompanyIdentity Pydantic v2 model + IdentityVersion dataclass
- `src/business_generator/identity/pipeline.py` - IdentityStatus enum + IdentityResult dataclass
- `src/business_generator/identity/generator.py` - generate_identity() + LiteLLM helpers
- `src/business_generator/config.py` - Added IDENTITY_DB_PATH and CONFIG_PATH constants
- `tests/conftest.py` - Added tmp_identity_db, mock_llm_response, populated_chroma fixtures
- `tests/test_identity_generator.py` - 4 IDENTITY-01 tests (all pass)

## Decisions Made

- generate_identity() is stateless — no SQLite writes; persistence and approval handled by identity/store.py in plan 02-02
- Ollama api_key defaults to 'ollama' string — LiteLLM requires non-None api_key even for local providers
- json.JSONDecodeError and pydantic.ValidationError both map to VALIDATION_ERROR; all other exceptions map to LLM_ERROR
- collection.get(limit=50) uses insertion-order sampling — deterministic and testable; spread sampling deferred

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None.

## User Setup Required

None - no external service configuration required for this plan.

## Next Phase Readiness

- CompanyIdentity, IdentityResult, IdentityStatus, and generate_identity() are ready for consumption by plan 02-02 (identity store + approval)
- Config pattern (load_llm_config / validate_llm_config) established and ready for Phase 3 extension
- No blockers for plan 02-02

---
*Phase: 02-company-identity-pin*
*Completed: 2026-03-15*
