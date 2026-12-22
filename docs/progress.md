# Progress log

Build agents read this file before starting a slice and append one Log entry when the slice is done. AgentR appends one Review agents entry when a review pass is done. Do not rewrite earlier entries.

## Current state

- Last completed agent: Agent 6, CI and deploy
- Next agent: Agent 7, integration
- Blockers: none
- Frontend: Agent 5 shipped the real-API screens. Agent 7 still owns end-to-end integration. Earlier log notes that mention Agent 5a are superseded.
- Deploy: private GitHub repo and IAM-authenticated Lambda Function URL. Browser click does not open the live URL. Slice work is committed locally and has not been pushed.
- Access: agents may ask the user to set up missing services. They must not request secret values in chat. Record setup requests and confirmations in the slice log, without secrets.

## Review agents

AgentR reviews do not change Current state or Next agent.

### YYYY-MM-DD — AgentR — short review scope

- Status: reviewed | changes applied | blocked
- Model tier:
- Review scope:
- Findings:
- Recommendations:
- Approved changes:
- Files changed:
- Commands run:
- Tests:
- Open issues:
- Notes:

### 2026-12-22 — AgentR — Agent 0 contracts

- Status: reviewed
- Model tier: High
- Review scope: Agent 0 freeze contracts
- Findings:
  - Agent 0 contracts match `docs/design.md`. Chosen stack only: SQLAlchemy, Pydantic, pytest.
  - First-pass unused-now symbols: `PipelineClock`, `RuleOut`, `catalog_header_map()`, `QualityScope`. Also noted `Issue` / `IssueOut` field duplication, and `SourcePrecedence.known_sources_present` only checks duplicate source labels.
  - Unused-now is a weak signal for this slice. Agent 0 froze shapes later agents consume.
- Recommendations:
  - First pass: remove `PipelineClock`, `RuleOut`, `catalog_header_map()`, and `QualityScope`; optional `IssueOut` alias of `Issue`; leave catalog role tuples, stage protocols, and dual rule storage.
  - After the freeze clarification: keep the unused contract symbols. No simplification required.
- Decisions:
  - User asked whether "unused" meant unused in Agent 0, unused in the repo now, or unused in every future spec from `docs/design.md`. AgentR answered: unused in the project as of now.
  - User decided slice 0 froze contracts, so unused-now symbols may stay.
  - Declined first-pass removals of `PipelineClock`, `RuleOut`, `catalog_header_map()`, and `QualityScope`.
  - Optional `IssueOut` alias was not approved. Leave `Issue` and `IssueOut` as frozen.
  - `SourcePrecedence.known_sources_present` remains a later contract note, not a change in this pass.
- Approved changes: none
- Files changed:
  - `docs/progress.md`
- Commands run:
  - `python -m pytest backend/tests/test_contracts.py -q`
- Tests: 11 passed
- Open issues:
  - `SourcePrecedence.known_sources_present` only rejects duplicate labels; it does not check that known sources are present.
- Notes:
  - Current state and Next agent unchanged.
  - Later AgentR passes should treat unused freeze symbols as allowed unless they add extra dependencies, duplicate runtime logic, or reopen contracts.

### 2026-12-22 — AgentR — whole backend implementation

- Status: changes applied
- Model tier: High
- Review scope: whole backend implementation since Agent 0. Extra attention: `backend/app/services.py`, `backend/app/db.py`, duplicated pipeline helpers, Agent 4 tests. Frontend restyle and Agent 6 CI/deploy were out of scope.
- Findings:
  - `_is_missing` was copied in coerce, validate, match, merge, and services. Coerce and validate built `AuditEventDraft` by hand while match and merge used `audit_event()`.
  - `AddressMatcherV1` tokenized each address twice through `address_tokens()` and `normalize_address()`.
  - `run_import` mixed `persistable_match_result()` with singleton fallbacks, rebuilt member keys from stored ids, and wrote match candidates in two loops.
  - `_PROPERTY_COLUMNS` repeated catalog names. `_count_issues` accepted dicts that callers never passed. `ensure_rule_pack` had an unused `pack=` argument. `_apply_edit` wrote raw values that coerce immediately replaced. Pipeline and reviewer audits built `AuditEventRow` separately.
  - Agent 4 tests duplicated CSV helpers and SQLite client setup. `conftest.py` still inserted `backend/` on `sys.path` after `pytest.ini` set `pythonpath`.
  - `db.py` matched the Neon/Lambda session design and added no extra libraries. Optional engine-setup cleanup was not treated as a main proposal.
  - Frozen Agent 0 symbols, dual rule storage, the matcher strategy interface, and stored pipeline objects were left in place.
- Recommendations:
  - Share one missing-value helper; route coerce and validate audits through `audit_event()`; derive normalized addresses from tokens already computed.
  - Persist clusters from merge decisions and match clusters; write candidates through one row builder; reuse stored member keys.
  - Derive `_PROPERTY_COLUMNS` from the catalog; count only `Issue` objects; drop unused wrappers and the unused pack argument; share audit-row construction; remove the overwritten edit assignment.
  - Point Agent 4 tests at shared fixtures.
  - Leave open behavior issues unfixed in this pass.
- Approved changes:
  - User approved the main proposals and asked to keep open issues open and documented.
  - Applied items 1-9 from the first-pass review. Did not apply the optional `db.py` cleanup.
- Files changed:
  - `backend/app/pipeline/coerce.py`
  - `backend/app/pipeline/validate.py`
  - `backend/app/pipeline/match.py`
  - `backend/app/pipeline/merge.py`
  - `backend/app/services.py`
  - `backend/tests/helpers.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_api.py`
  - `backend/tests/test_health.py`
  - `docs/progress.md`
- Commands run:
  - `python -m pytest -q`
- Tests: 63 passed
- Open issues:
  - Source-level quality snapshots copy import-wide `counts_before` / `counts_after`.
  - `_working_from_record()` drops `zip_class` and `date_outcomes`, so a review edit revalidates other rows in the import with incomplete ZIP/date state.
  - `_jsonable()` converts top-level `Decimal` values only. Nested dicts can still hold `Decimal`.
  - Weak-match approve rematches from records whose issues were cleared.
  - Starlette still warns that TestClient prefers `httpx2` over `httpx`.
  - `SourcePrecedence.known_sources_present` only rejects duplicate labels; it does not check that known sources are present.
- Notes:
  - Current state and Next agent unchanged.
  - `backend/app/services.py.bak` is a pre-simplification backup of the Agent 4 orchestrator. Keep it until the user confirms the backup can be deleted.
  - `persistable_match_result()` remains for the Agent 3 merge test. Runtime import persistence now reads merge decisions and match clusters directly.

## Log

### YYYY-MM-DD — Agent N — short slice name

- Status: done | blocked
- Model tier:
- Files changed:
- Commands run:
- Tests:
- Open issues:
- Notes for the next agent:

### 2026-12-22 — Agent 0 — freeze contracts

- Status: done
- Model tier: High
- Files changed:
  - `backend/app/__init__.py`
  - `backend/app/contracts/__init__.py`
  - `backend/app/contracts/enums.py`
  - `backend/app/contracts/field_catalog.py`
  - `backend/app/contracts/rule_pack.py`
  - `backend/app/contracts/types.py`
  - `backend/app/contracts/models.py`
  - `backend/app/contracts/api.py`
  - `backend/app/contracts/pipeline.py`
  - `backend/tests/conftest.py`
  - `backend/tests/test_contracts.py`
  - `docs/progress.md`
- Commands run:
  - `python -m pip install "sqlalchemy>=2.0" "pydantic>=2.0" pytest`
  - `python -m pytest backend/tests/test_contracts.py -q`
- Tests: 11 passed
- Open issues:
  - No `requirements.txt` or pytest config yet; Agent 1 owns those.
  - Default rule-pack values, alias maps, and residential bounds are not written; Agent 2 owns the pack data.
- Notes for the next agent:
  - Python package root is `backend/`. Import contracts as `from app.contracts...`.
  - Do not overwrite or relocate `backend/app/contracts/` or `backend/tests/test_contracts.py`.
  - Frozen required CSV headers: `address`, `city`, `state`, `zip`, `list_price`, `source`. Other catalog fields are optional headers. Extra columns are retained.
  - Inbound `id` is stored and never trusted as identity. Estimate fields stay labeled as estimates.
  - Product API routes are listed in `app.contracts.api.API_ROUTES`. Agent 1 may add `GET /health` only.
  - SQLAlchemy metadata lives on `app.contracts.models.Base`. Agent 4 owns engine/session wiring.
  - Pipeline stage order is `stage → coerce → validate → match → merge`. Agent 2 implements coerce/validate. Agent 3 implements match/merge. Agent 4 orchestrates staging and persistence.
  - Keep `backend/tests/conftest.py` on the path so `app` imports work from the repo root.

### 2026-12-22 — Agent 1 — scaffold

- Status: done
- Model tier: Low / fast
- Files changed:
  - `backend/app/main.py`
  - `backend/requirements.txt`
  - `backend/tests/test_health.py`
  - `pytest.ini`
  - `frontend/` Vite React TS Tailwind app
  - `.env.example`
  - `.github/workflows/ci.yml`
  - `scripts/run-backend.sh`
  - `scripts/run-frontend.sh`
  - `scripts/test.sh`
  - `.gitignore`
  - `docs/progress.md`
- Commands run:
  - `python -m pip install "fastapi>=0.115" "uvicorn[standard]>=0.32" "httpx>=0.27" "sqlalchemy>=2.0" "pydantic>=2.0" pytest`
  - `npm create vite@latest frontend -- --template react-ts`
  - `npm install` and `npm install tailwindcss @tailwindcss/vite` in `frontend/`
  - `npm run build` in `frontend/`
  - `python -c "from app.main import app"`
  - `python -m pytest --collect-only -q`
  - `python -m pytest -q`
  - `python -m uvicorn app.main:app --host 127.0.0.1 --port 8000`
  - `curl http://127.0.0.1:8000/health`
- Tests: 12 passed (`test_contracts.py` 11, `test_health.py` 1)
- Open issues:
  - FastAPI TestClient warns that Starlette prefers `httpx2` over `httpx`. Tests still pass with `httpx`.
  - `.github/workflows/ci.yml` is a placeholder. Agent 6 owns the real CI and deploy workflow.
  - Default rule-pack values, alias maps, and residential bounds are not written; Agent 2 owns the pack data.
- Notes for the next agent:
  - Install backend deps with `python -m pip install -r backend/requirements.txt`.
  - Run the API with `bash scripts/run-backend.sh` from the repo root. Health check is `GET /health`.
  - Run the SPA with `bash scripts/run-frontend.sh`. Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`.
  - Run tests with `bash scripts/test.sh` or `python -m pytest -q` from the repo root. `pytest.ini` sets `pythonpath = backend`.
  - Copy `.env.example` to `.env` and set `DATABASE_URL` locally. Do not commit `.env`.
  - Product routes in `API_ROUTES` are still unimplemented. Agent 4 owns API and persistence. Agent 4 also owns engine/session wiring.
  - Agent 2 should add coerce/validate under `backend/app/pipeline/` and the default pack under `backend/app/rules/`. Do not reopen `backend/app/contracts/`.
  - Agent 5a may start the frontend shell against mocked API types. The current `frontend/src/App.tsx` is a placeholder only.
  - Do not overwrite or relocate `backend/app/contracts/` or `backend/tests/test_contracts.py`.

### 2026-12-22 — Agent 2 — coerce and validate

- Status: done
- Model tier: High
- Files changed:
  - `backend/app/pipeline/__init__.py`
  - `backend/app/pipeline/stage.py`
  - `backend/app/pipeline/coerce.py`
  - `backend/app/pipeline/validate.py`
  - `backend/app/rules/__init__.py`
  - `backend/app/rules/loader.py`
  - `backend/app/rules/default_pack.json`
  - `backend/tests/helpers.py`
  - `backend/tests/test_stage.py`
  - `backend/tests/test_coerce.py`
  - `backend/tests/test_validate.py`
  - `backend/tests/test_rule_pack.py`
  - `docs/progress.md`
- Commands run:
  - `python -m pytest -q`
- Tests: 43 passed (`test_contracts.py` 11, `test_health.py` 1, Agent 2 tests 31)
- Open issues:
  - Address coerce currently trims and collapses whitespace. Suffix and token normalization for matching remain with Agent 3, using `matcher.street_suffix_aliases` from the default pack.
  - FastAPI TestClient still warns that Starlette prefers `httpx2` over `httpx`.
- Notes for the next agent:
  - Load the active pack with `from app.rules.loader import load_default_rule_pack`. Changing a threshold is a pack edit.
  - Stage with `CsvImportStage`, coerce with `CatalogCoerceStage`, validate with `RuleValidateStage`. Catalog is `FIELD_CATALOG`.
  - Coerce writes `WorkingRecord` values, `zip_class`, `date_outcomes`, `source_normalized`, lineage, and coerce audit events. Ambiguous dates stay unresolved.
  - Validate attaches missing, invalid, and suspicious issues from pack rules. `flag` keeps the working value. `review` drafts queue items and sets `pending_review`.
  - City majority spelling by state+ZIP runs in validate and writes an audit event when it rewrites a minority spelling.
  - Default residential bounds, alias maps, outlier settings, source precedence, and street-suffix aliases live in `backend/app/rules/default_pack.json`.
  - Do not reopen `backend/app/contracts/`. Agent 3 owns match and merge. Agent 4 owns API orchestration and persistence. Agent 5a may still start the frontend shell against mocked API types.

### 2026-12-22 — Agent 3 — match and merge

- Status: done
- Model tier: High
- Files changed:
  - `backend/app/pipeline/__init__.py`
  - `backend/app/pipeline/address.py`
  - `backend/app/pipeline/audit.py`
  - `backend/app/pipeline/clusters.py`
  - `backend/app/pipeline/match.py`
  - `backend/app/pipeline/merge.py`
  - `backend/tests/test_match.py`
  - `backend/tests/test_merge.py`
  - `docs/progress.md`
- Commands run:
  - `python -m pytest -q`
- Tests: 55 passed (`test_contracts.py` 11, `test_health.py` 1, Agent 2 tests 31, Agent 3 tests 12)
- Open issues:
  - `MatchResult` has no records field, so `AddressMatchStage` writes identity issues and weak-match `pending_review` dispositions onto the incoming working records in place.
  - FastAPI TestClient still warns that Starlette prefers `httpx2` over `httpx`.
- Notes for the next agent:
  - Normalize addresses with `normalize_address` / `address_tokens` and `rule_pack.matcher.street_suffix_aliases`. Coerce still leaves display addresses trimmed only.
  - Match with `AddressMatchStage().match(records, pack, [AddressMatcherV1()])`. Exact normalized address + state auto-clusters. Same address + ZIP without a shared state, and token overlap at or above `token_overlap_review_threshold`, go to review. Inbound `id` is never used as identity.
  - Merge with `ClusterMergeStage().merge(match.clusters, records, pack, FieldAwareMergePolicy())`. Singletons are merged too. Missing or invalid values fall through. Agreeing identity/physical fields prefer `source_precedence`. A majority cluster value discards a peer outlier and audits it. Two remaining valid disagreements open one `field_conflict` review item. `source`, `id`, and `record_id` do not open disagreement review.
  - Persist clusters with `persistable_match_result(match_result, merge_result)`. Helpers key members by `record_key`; Agent 4 assigns UUIDs and writes rows.
  - Build audit drafts with `app.pipeline.audit.audit_event`. Match and merge already emit drafts for auto-cluster, field selection, outlier discard, and merged losers.
  - Weak-match review drafts live on `MatchResult.review_item_drafts`. Field-conflict drafts live on `MergeDecision.review_item_drafts`.
  - Do not reopen `backend/app/contracts/`. Agent 4 owns API orchestration, Neon/Lambda sessions, and persistence. Do not start a mocked frontend shell.

### 2026-12-22 — Agent 4 — API and persistence

- Status: done
- Model tier: Medium
- Files changed:
  - `backend/app/db.py`
  - `backend/app/main.py`
  - `backend/app/routes.py`
  - `backend/app/services.py`
  - `backend/requirements.txt`
  - `backend/tests/test_api.py`
  - `backend/tests/test_health.py`
  - `docs/progress.md`
- Commands run:
  - `python -m pip install -r backend/requirements.txt`
  - `python -m pytest -q`
  - Neon connect, `init_db()`, import, engine dispose, and re-read through the API
- Tests: 63 passed (`test_contracts.py` 11, `test_health.py` 1, Agent 2 tests 31, Agent 3 tests 12, Agent 4 tests 8)
- Access:
  - Requested: Neon project/database and a local `.env` with `DATABASE_URL` set to the pooled connection string. Asked for setup only, not secret values.
  - Confirmed: user reported the setup was done. `.env` exists and `DATABASE_URL` is configured. Connection and table creation succeeded. Secret values were not recorded.
- Open issues:
  - FastAPI TestClient still warns that Starlette prefers `httpx2` over `httpx`.
  - `scripts/run-backend.sh` does not export `.env` itself. The API loads repo-root `.env` on startup when `DATABASE_URL` is unset in the process environment.
- Notes for the next agent:
  - Copy `.env.example` to `.env` and set `DATABASE_URL` to the Neon pooled URL. Do not commit `.env`. The API reads that file and does not fall back to SQLite.
  - Sessions use NullPool and short-lived connections. Tests point `DATABASE_URL` at SQLite and do not need Neon.
  - Product routes are the frozen `API_ROUTES`. `POST /api/imports` takes multipart field `file`. Schema failures return 400 and leave canonical properties unchanged.
  - Pipeline order is stage → coerce → validate → match → merge. Cleaning rules stay in the pack and pipeline.
  - Review approve, reject, and edit persist. Trusted export is `GET /api/exports/properties.csv`.
  - A later import does not overwrite a reviewer-edited canonical row; it opens an `import_conflict` review item.
  - Agent 5 should use this real API. Agent 6 still owns CI, Lambda, and deploy. Do not reopen `backend/app/contracts/`.

### 2026-12-22 — Agent 5 — frontend

- Status: done
- Model tier: Medium
- Files changed:
  - `frontend/public/favicon.svg`
  - `frontend/src/App.tsx`
  - `frontend/src/api.ts`
  - `frontend/src/types.ts`
  - `frontend/src/format.ts`
  - `frontend/src/icons.tsx`
  - `frontend/src/ui.tsx`
  - `frontend/src/ClusterView.tsx`
  - `frontend/src/index.css`
  - `frontend/src/screens/ImportScreen.tsx`
  - `frontend/src/screens/ReviewScreen.tsx`
  - `frontend/src/screens/PropertiesScreen.tsx`
  - `frontend/src/screens/HistoryScreen.tsx`
  - `docs/progress.md`
- Commands run:
  - `npm run build` in `frontend/`
  - `npm run lint` in `frontend/`
  - `bash scripts/run-backend.sh`
  - `bash scripts/run-frontend.sh`
  - `python -m pytest -q`
  - Browser pass: import, report, review edit/approve, property history, export, refresh, phone width
- Tests: 63 passed. Frontend `tsc -b && vite build` succeeded. Oxlint reported only set-state-in-effect warnings.
- Open issues:
  - Frozen routes have no `GET /api/review-items/{id}`. The queue uses list summaries, then `GET /api/clusters/{id}` and `GET /api/properties/{id}` when those ids are present. Action responses still return `ReviewItemDetail`.
  - `GET /api/imports` summary `review_open_count` stays at the import-time snapshot. `GET /api/imports/{id}` refreshes the live open count on the report.
  - After a field-conflict approve, one canonical property can remain trusted with a blank address and list price. That is backend merge/review behavior, not a frontend transform.
  - FastAPI TestClient still warns that Starlette prefers `httpx2` over `httpx`.
- Notes for the next agent:
  - Run the SPA with `bash scripts/run-frontend.sh`. Vite proxies `/api` and `/health` to `http://127.0.0.1:8000`. Hash routes are `#/`, `#/review`, `#/properties`, and `#/history`.
  - The UI calls the frozen product routes only. Cleaning stays in the pipeline and rule pack.
  - Estimate fields are labeled as estimates on property detail and review edit forms.
  - Agent 6 owns CI, Lambda packaging, and deploy. Agent 7 owns end-to-end integration, including a seed-file import through the product. Do not reopen `backend/app/contracts/`.

### 2026-12-22 — Agent 6 — CI and deploy

- Status: done
- Model tier: Medium
- Files changed:
  - `.env.example`
  - `.github/workflows/ci.yml`
  - `.gitignore`
  - `backend/app/main.py`
  - `backend/app/lambda_handler.py`
  - `backend/requirements.txt`
  - `backend/tests/test_deploy.py`
  - `scripts/package-lambda.sh`
  - `scripts/deploy-lambda.sh`
  - `scripts/lambda-trust.json`
  - `docs/design.md`
  - `docs/implementation-plan.md`
  - `docs/progress.md`
- Commands run:
  - `python -m pip install -r backend/requirements.txt`
  - `python -m pytest -q`
  - `npm run build` in `frontend/`
  - Docker Linux package: `bash scripts/package-lambda.sh`
  - Local Lambda runtime smoke test for `/health`, `/`, and `/api/rules`
  - `SKIP_LIVE_CHECK=1 AWS_PROFILE=truelist AWS_REGION=us-east-2 bash scripts/deploy-lambda.sh`
  - Signed live checks for `/health`, `/`, `/api/rules`, and `/api/imports`
- Tests: 66 passed. Signed live `GET /health` returned `{"status":"ok"}`. Unsigned `GET /health` returned 403.
- Access:
  - Requested: AWS CLI profile, least-privilege deploy policy, Lambda execution role, private GitHub remote, and Actions secrets. Asked for setup only, not secret values. Later asked the user to set Lambda `DATABASE_URL` in the AWS console.
  - Confirmed: user configured profile `truelist`, region `us-east-2`, IAM user `truelist-deploy`, role `truelist-lambda-role`, private origin, Actions secrets, and Lambda `DATABASE_URL`. Secret values were not recorded.
- Open issues:
  - The live Function URL uses `AWS_IAM`, so a normal browser click cannot open the app.
  - GitHub Actions has not run on the remote because this slice has not been pushed.
  - Challenge submission still needs a later approved switch to a clickable URL, plus a public or shared repo.
  - FastAPI TestClient still warns that Starlette prefers `httpx2` over `httpx`.
- Notes for the next agent:
  - Live URL: `https://3tlucfdvcxa6seyatsbejjuxeq0fmehv.lambda-url.us-east-2.on.aws/`
  - Auth type is `AWS_IAM`. Sign requests with profile `truelist` in `us-east-2`. Do not make the URL public unless the user approves the submission switch.
  - Do not read `.env` or Lambda environment values. `DATABASE_URL` is set on the function in the AWS console.
  - Package with `bash scripts/package-lambda.sh` on Linux. Deploy with `AWS_PROFILE=truelist AWS_REGION=us-east-2 bash scripts/deploy-lambda.sh`.
  - Local pytest still uses SQLite. Agent 7 owns end-to-end integration, including a seed-file import through the product.
  - Do not reopen `backend/app/contracts/`. Do not commit or push unless the user asks.
