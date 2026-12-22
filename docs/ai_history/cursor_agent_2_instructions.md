# Agent 2 instructions
_Exported on 12/22/2026 at 13:32:43 CST from Grok Build (3.35.11)_

---

**User**

You are Agent 2. Please follow agents.md

---

**Grok Build**

I'll start by reading the project docs in the order AGENTS.md specifies, then the Agent 2 packet.

Agent 2 owns coerce and validate. Next I’ll read the frozen contracts and see what already exists in the files this slice is allowed to touch.

The frozen pipeline contract assigns staging, coerce, and validate to this slice. I’ll add those modules, the default rule pack, and tests that generate values instead of using the seed file.

I’ll write the default pack and loader first, then the pipeline stages that consume them.

Tests passed. I’ll append the Agent 2 log entry and update Current state in the progress log.

Agent 2 is done. Coerce, validate, catalog-driven staging, and the default rule pack are in place, and pytest is green.

The pipeline now:
- Stages a CSV from the field catalog. Empty files, unreadable CSV, duplicate headers, and missing required headers reject the import. Extra columns stay on the raw row. Blank rows are skipped and counted.
- Coerces format-only changes: whitespace, casing, money, units, unambiguous dates, ZIP+4 to 5-digit ZIP, and enum/source labels. Every auto-change writes an audit event. Ambiguous dates stay unresolved.
- Validates from the rule pack. Missing, invalid, and suspicious stay separate. `flag` keeps the working value. `review` drafts a queue item.

Default residential bounds, alias maps, outlier settings, and street-suffix aliases live in `backend/app/rules/default_pack.json`. Changing a threshold is a pack edit.

`python -m pytest -q` → **43 passed**.

`docs/progress.md` now lists Agent 2 as complete. Next agent is Agent 3, match and merge.

