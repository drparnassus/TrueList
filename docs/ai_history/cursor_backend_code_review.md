# Backend code review
_Exported on 12/22/2026 at 13:33:38 CST from Grok Build (3.35.11)_

---

**User**

You are AgentR. Follow AGENTS.md.

Review scope: the whole backend implementation. A review has not been performed since Agent 0's work.

Read docs/design.md, docs/progress.md, the Agent R packet in docs/implementation-plan.md, the frozen contracts, and the backend files in that scope. Do not read or touch .env.

Focus on redundant logic, unused code, extra dependencies, and overengineering. Give extra attention to backend/app/services.py, backend/app/db.py, duplicated pipeline helpers, and Agent 4 tests.

Leave frozen Agent 0 contract symbols, dual rule storage, the matcher strategy interface, and stored pipeline objects unless they add extra dependencies, duplicate runtime logic, or reopen contracts. Do not restyle the frontend or review Agent 6 CI/deploy.

First pass only: report findings and recommended simplifications. Do not edit files.

---

**Grok Build**

I'll start by reading the design, progress log, Agent R packet, and frozen contracts, then review the backend files in scope.

Docs and the Agent R packet are in. Next I’ll list the backend tree and read the frozen contracts plus the implementation files in review scope.

I’ll read the frozen contracts and the Agent 4 files first, then the pipeline and remaining backend modules.

The backend review is complete. No files were edited. `python -m pytest -q` reported **63 passed**.

The implementation matches the frozen stack and pipeline order. Cleaning stays in the pack and stages. The API orchestrates and persists. Extra attention went to `services.py`, `db.py`, duplicated pipeline helpers, and Agent 4 tests.

## Leave as-is

These stay unless a later pass finds extra dependencies, duplicated runtime logic, or a contract reopen:

- Frozen Agent 0 symbols, including unused-now `PipelineClock`, `RuleOut`, `catalog_header_map()`, and `QualityScope`
- Dual rule storage: `rule_packs.payload` plus `rules` rows
- Matcher strategy interface and stored pipeline objects
- `quality_snapshots` writes, even though no route reads them yet
- Catalog `validators` tuples and matcher `exact_cluster_keys` / `weak_candidate_keys`: frozen contract data

`db.py` has no extra libraries. The hand-rolled `.env` loader avoids `python-dotenv`. `NullPool` matches the Neon/Lambda design. SQLite is only a test override.

## Findings

### Duplicated pipeline helpers

`_is_missing` is copied in `coerce.py`, `validate.py`, `match.py`, `merge.py`, and `services.py`. Same null/blank check each time.

Agent 3 added `audit_event()` for shared audit drafts. `match.py` and `merge.py` use it. `coerce.py` and `validate.py` still build `AuditEventDraft(...)` by hand.

`AddressMatcherV1` calls both `address_tokens()` and `normalize_address()`. `normalize_address()` already tokenizes, so each address is tokenized twice.

### `backend/app/services.py`

`run_import` is the main tangle.

- Cluster persistence calls `persistable_match_result()`, then rebuilds member keys, blocking keys, and status with singleton fallbacks. That helper only emits match clusters, not merge singletons, so the API path cannot use it cleanly.
- Persistable payloads already include candidate dicts. `run_import` ignores those and writes `MatchCandidateRow` from `matched.clusters`, then writes weak-match candidates again from review-draft payloads.
- After clusters are stored, member keys are recovered by scanning `record_rows` for ids already known in the earlier loop.
- `_PROPERTY_COLUMNS` repeats catalog names already in `V1_FIELD_NAMES`, minus `id` and `record_id`.
- `_count_issues` accepts Issue objects or dicts. Current callers only pass Issue objects.
- `ensure_rule_pack(..., pack=)` is never called with a pack.
- `_apply_edit` writes raw edit values onto `working_values`, then immediately replaces them with coerce output.
- `_write_audit` and `_reviewer_audit` both construct `AuditEventRow`.
- `_issue_out` and `_page` are one-line wrappers.

`RuleRow` is written and never read. That is the allowed dual storage, so it stays.

### `backend/app/db.py`

Engine setup is small and appropriate. `get_engine()` and `configure_engine()` both build the same `sessionmaker`. The in-memory `StaticPool` branch is unused: tests use file SQLite. Those are minor.

### Agent 4 tests

The eight API tests cover the packet floor at smoke level: upload/report, bad headers, review edit persist, export, refresh, rules, clusters.

Gaps and duplication:

- `test_api.py` rebuilds CSV helpers instead of using `tests/helpers.py`.
- `test_health.py` repeats the SQLite engine setup from the API `client` fixture.
- `test_review_actions_persist` edits a missing address, then approves leftover items only `if remaining`. It does not assert the property address, and it never hits reject.
- `tests/conftest.py` still inserts `backend/` on `sys.path` even though `pytest.ini` already sets `pythonpath = backend`.

Do not drop these tests. Tighten or share setup only.

### Unused re-exports

Nothing imports `app.pipeline`, `app.rules`, or `app.contracts` as packages. Callers import submodules. The `__init__.py` re-export lists are unused. Low priority.

## Recommended simplifications

Approve any subset. Each item is meant to keep behavior, contracts, and coverage.

1. **Share one missing-value helper** used by coerce, validate, match, merge, and services.
2. **Route coerce and validate audits through `audit_event()`.**
3. **In `AddressMatcherV1`, derive the normalized address from the tokens already computed.**
4. **Persist clusters from `merged.decisions` plus `matched.clusters`.** Drop the persistable-payload fallbacks in `run_import`. Keep `persistable_match_result()` for the Agent 3 test.
5. **Write match candidates once**, from cluster pairs and weak-match drafts, through one local row builder. Reuse the member-key list already computed for each cluster.
6. **Derive `_PROPERTY_COLUMNS` from `V1_FIELD_NAMES`.** Count only `Issue` objects. Drop the unused `pack=` argument on `ensure_rule_pack`. Inline `_issue_out` / `_page` if you want the wrappers gone.
7. **Remove the overwritten raw assignment in `_apply_edit`.** Keep the coerce/validate pass.
8. **Share `AuditEventRow` construction** between pipeline drafts and reviewer events.
9. **Point Agent 4 tests at shared fixtures:** reuse `helpers.py` CSV builders, share the SQLite client setup with the health test, and drop the redundant `conftest.py` path insert.
10. **Optional `db.py` cleanup:** one private helper for engine plus sessionmaker; drop the unused in-memory `StaticPool` branch if tests stay on file SQLite.

Skip a `services.py` file split. That would add modules without removing logic.

## Open issues, not simplification cuts

These change behavior or stored output, so they are not in the list above:

- Source-level quality snapshots copy import-wide `counts_before` / `counts_after`.
- `_working_from_record()` drops `zip_class` and `date_outcomes`, so a review edit revalidates other rows in the import with incomplete ZIP/date state.
- `_jsonable()` converts top-level `Decimal` values only. Nested dicts can still hold `Decimal`.
- Weak-match approve rematches from records whose issues were cleared.
- Starlette still warns that TestClient prefers `httpx2` over `httpx`.

Say which numbered items to apply. After approval I will change only those, rerun the touched tests, and append the Review agents entry.

---

**User**

approve main proposals, keep open issues open and documented as such when you do your progress entry. 

---

**Grok Build**

I’ll apply the approved simplifications, leave the open issues unchanged, and record both in the progress log. First I’m backing up `services.py` and re-reading the files those edits touch.

Applying the shared helper, audit writer, matcher, persistence, and test-fixture changes next. Optional `db.py` cleanup stays out.

The approved backend simplifications are in place. Open issues were left unchanged and recorded in the progress log. `python -m pytest -q` still reports **63 passed**.

What changed:

- Coerce, validate, match, merge, and services now share one `is_missing()` helper.
- Coerce and validate write audits through `audit_event()`.
- The matcher derives the normalized address from tokens it already computed.
- Import persistence reads merge decisions and match clusters directly, writes candidates through one helper, and reuses the stored member-key list.
- `_PROPERTY_COLUMNS` comes from the catalog. Issue counting, audit-row writes, and the review-edit path are simpler.
- Agent 4 tests use shared CSV helpers and one SQLite client fixture.

Left as-is: frozen contracts, dual rule storage, the matcher interface, stored pipeline objects, `db.py`, and the five open behavior issues from the first pass.

`backend/app/services.py.bak` is the pre-change copy of the orchestrator. I will delete it after you confirm the backup is no longer needed.

---

**User**

leave the bak. commit your work

---

**Grok Build**

I’ll leave the backup in place and commit the simplification work. Checking git status, the diff, and recent commit messages first.

Committed the AgentR simplifications as `2409cb1` on `master`: **Apply approved backend simplifications from the AgentR review.**

`backend/app/services.py.bak` is still on disk and was left out of the commit. `.env.example` also stayed unstaged; the only local change there is a missing trailing newline, which was not part of this work.

---

**User**

add the bak to gitignore

---

**Grok Build**

`*.bak` is now in `.gitignore`, so `backend/app/services.py.bak` stays on disk and no longer shows up as an untracked file. The `.gitignore` change is uncommitted.

---

**User**

Is the project ready for agent5?

---

**Grok Build**

I’ll check the Agent 5 packet, current progress, and whether the real API is in place for a frontend pass.

Yes. Agent 5 can start against the real API.

The plan requires Agent 5 to begin after Agent 4, using live routes rather than a mocked shell. That condition is met: product routes are implemented, pytest is **63 passed**, and `docs/progress.md` lists Agent 5 as next with no blockers. The Vite app is still the scaffold in `frontend/src/App.tsx`, and it already proxies `/api` and `/health` to `http://127.0.0.1:8000`.

Agent 5 should read the frozen API schemas, the screen list, and the core flow, then build import, report, review, history, and export on that API. Cleaning stays on the backend.

Open backend issues from the AgentR pass are still documented: source-level quality counts, review-edit ZIP/date revalidation, nested `Decimal` JSON, and weak-match approve. Those are follow-up backend fixes. They do not block the frontend slice.

