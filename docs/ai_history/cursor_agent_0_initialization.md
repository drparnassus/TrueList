# Agent 0 initialization
_Exported on 12/22/2026 at 13:31:39 CST from Grok Build (3.35.11)_

---

**User**

You are Agent 0. Follow AGENTS.md.

---

**Grok Build**

I'll start by reading the project docs in the order AGENTS.md specifies, then implement only the assigned Agent 0 slice.

Agent 0 freezes the contracts later agents will implement against. I'll inspect the repo layout and the challenge field names without loading the full messy CSV.

Contracts will live as typed Python modules so later agents can implement stages without this chat. I’m writing the shared enums, field catalog, and rule-pack schema first.

Agent 0 is done. The contracts are frozen in code so later agents can implement a stage from the files alone.

**What is frozen**

- Field catalog in `backend/app/contracts/field_catalog.py`: 20 v1 fields, types, merge roles, normalizers, and validators. Required headers are `address`, `city`, `state`, `zip`, `list_price`, and `source`. Other catalog columns are optional headers. Extra columns stay on the raw row.
- Rule-pack schema in `backend/app/contracts/rule_pack.py`: rule ids, actions, source precedence, matcher/merge/outlier config. Thresholds live in the pack.
- SQLAlchemy models in `backend/app/contracts/models.py` for every stored object in the design.
- Pydantic API schemas in `backend/app/contracts/api.py` for the design REST surface.
- Pipeline interfaces in `backend/app/contracts/pipeline.py`: stage → coerce → validate → match → merge.

Inbound `id` is stored and never used as house identity. Estimate fields stay labeled as estimates.

**Checks**

`python -m pytest backend/tests/test_contracts.py -q` — 11 passed.

Progress is logged in `docs/progress.md`. Next is Agent 1, scaffold. Agent 1 should keep `backend/app/contracts/` in place and may add `GET /health` only.

