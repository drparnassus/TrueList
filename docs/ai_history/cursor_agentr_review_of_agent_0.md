# AgentR review of Agent 0
_Exported on 12/22/2026 at 13:32:16 CST from Grok Build (3.35.11)_

---

**User**

AgentR review agent 0

---

**Grok Build**

I'll start by reading the design, progress log, and the Agent 0 packet so the review stays in the named scope.

Agent 0 froze the contracts. I'll read those files and the slice tests next, then report findings without editing anything.

I’ll check which contract symbols are actually used, then run the Agent 0 tests so the review is based on the current freeze.

Agent 0’s freeze is in good shape for later slices: the catalog, rule pack, models, API shapes, and pipeline protocols match the design, tests still pass (11), and the slice adds no extra libraries. The contract surface is large because later agents need it. The items below are unused or duplicate pieces inside that freeze.

## Findings

**Unused symbols.** These are defined and never referenced by the other contract modules or `test_contracts.py`:

- `PipelineClock` in `backend/app/contracts/types.py`
- `RuleOut` in `backend/app/contracts/api.py` (`RulePackResponse` already returns the full `RulePack`)
- `catalog_header_map()` in `backend/app/contracts/field_catalog.py` (`normalize_header()` and `get_field()` already cover header matching)
- `QualityScope` in `backend/app/contracts/enums.py` (`QualitySnapshotRow.scope` is a plain string)

**Second year hook.** `RulePack.current_year_override` already lets tests pin `year_built` bounds. `PipelineClock` is a second, unused way to inject time.

**Duplicate issue shapes.** `Issue` and `IssueOut` have the same fields. That split is understandable (pipeline vs API), so this is optional, not a required cut.

**Validator name.** `SourcePrecedence.known_sources_present` only rejects duplicate source labels. It does not check that known sources are present. That is a naming/behavior mismatch, not extra machinery.

**Leave in place.** `IDENTITY_FIELDS`, `PHYSICAL_FIELDS`, `LISTING_FIELDS`, `enabled_rules()`, the three Pydantic base classes, `RuleRow` beside pack `payload`, and the stage protocols are freeze surface for Agents 2–4. Cutting those would reopen contracts or drop later hooks.

No extra dependencies. `sqlalchemy`, `pydantic`, and `pytest` are the chosen stack.

## Recommendations

Safe simplifications, same behavior and tests:

1. Remove `PipelineClock`. Keep `current_year_override` as the year_built test hook.
2. Remove unused `RuleOut`. Keep `RulePackResponse`.
3. Remove unused `catalog_header_map()`. Keep `normalize_header()` and `get_field()`.
4. Remove unused `QualityScope`, or have Agent 4 use it on snapshot `scope`. Removal is the smaller freeze.

Optional, lower value:

5. Make `IssueOut` an alias of `Issue` if you want one issue shape. This changes the API type name unless `IssueOut` stays as the alias.

Do not apply the `SourcePrecedence` validator rename/behavior change in this review. That would change pack validation.

I have not edited any files. After you approve or decline these items, I can apply only the approved cuts, rerun `python -m pytest backend/tests/test_contracts.py -q`, and append the Review agents entry in `docs/progress.md`.

Proposed progress wording, for when you want that log written:

```markdown
### 2026-12-22 — AgentR — Agent 0 contracts

- Status: reviewed
- Model tier: High
- Review scope: Agent 0 freeze contracts
- Findings: unused PipelineClock, RuleOut, catalog_header_map, QualityScope; Issue/IssueOut field duplication; SourcePrecedence validator name does not match its duplicate-only check
- Recommendations: remove the four unused symbols; optional IssueOut alias; leave catalog role tuples, stage protocols, and dual rule storage
- Approved changes: none
- Files changed: none
- Commands run: python -m pytest backend/tests/test_contracts.py -q
- Tests: 11 passed
- Open issues: SourcePrecedence.known_sources_present only checks duplicates
- Notes: first pass only; Current state unchanged
```

---

**User**

are you describing things that are merely unused in the slice of agent 0, or are unused in the project as of now, or are unused not only now but in all future possible specs as suggested by design.md?

---

**Grok Build**

Those four items were unused **in the project as of now**. Only Agent 0 exists, so that check was “nothing currently imports or calls this.”

That is a weaker bar than the one that matters for a freeze. Agent 0’s job is to name shapes later agents will use. Many contract types are unused in the Agent 0 slice and unused in the repo today, and they still belong because `design.md` and later packets need them.

Against `design.md` and later specs:

- **`PipelineClock`**: design requires `year_built` bounds relative to the current year. It does not require a clock object. `RulePack.current_year_override` already covers a testable year. A later agent could still inject time some other way.
- **`RuleOut`**: design requires `GET /api/rules` so the active pack is inspectable. `RulePackResponse` already returns the full `RulePack`. Design does not require a second per-rule DTO.
- **`catalog_header_map()`**: design requires catalog-driven header matching. `normalize_header()` and `get_field()` already do that. A later import stage can build the same map locally if it wants one.
- **`QualityScope`**: design requires quality **per import and per source**, stored on `quality_snapshots`. The snapshot row already has a `scope` string. Design does not require this enum. Agent 4 still needs the two scope values; it can use `"import"` / `"source"` or this enum.

So the earlier “unused” label meant unused today, including inside Agent 0. It did **not** mean “design.md and every later slice can never need this.” For `QualityScope` in particular, the concept is in the design even though the enum is unused now.

I would keep the review findings as “unused in the current repo, and not required as named symbols by `design.md`.” I would not treat them as proven dead for every future implementation.

---

**User**

the point was to freeze contracts in slice 0, so we can allow for things to be unused. 

---

**Grok Build**

You’re right. Slice 0 exists to freeze names and shapes for later agents, so unused-now is expected. I used the wrong bar when I treated those symbols as cleanup targets.

Revised Agent 0 review: leave the freeze as written.

`PipelineClock`, `RuleOut`, `catalog_header_map()`, `QualityScope`, `IDENTITY_FIELDS`, `PHYSICAL_FIELDS`, `LISTING_FIELDS`, `enabled_rules()`, `Issue` / `IssueOut`, and the stage protocols can sit unused until Agents 2–4 consume them. Removing them now would reopen contracts.

Under that standard, Agent 0 does not need simplification. The slice uses the chosen stack only, tests still pass, and the frozen catalog, rule pack, models, API schemas, and pipeline interfaces match `design.md`.

The `SourcePrecedence.known_sources_present` name is still a mismatch with its duplicate-only check. That is a contract-note for later, not a reason to cut unused freeze surface.

I have not edited files. If you want this pass closed, I can append a Review agents entry that records: unused freeze symbols kept, no approved changes, Current state unchanged.

---

**User**

Close this pass. make sure to record your suggestions as well as my decisons to your proposals

---

**Grok Build**

I’ll append the Review agents entry with the original suggestions and your decisions, and leave Current state unchanged.

This AgentR pass is closed. The review is recorded in `docs/progress.md`, and Current state is unchanged: Agent 1 is still next.

The log keeps both the first-pass suggestions and your decisions:

- First pass proposed removing unused-now `PipelineClock`, `RuleOut`, `catalog_header_map()`, and `QualityScope`, plus an optional `IssueOut` alias.
- You decided slice 0 froze contracts, so unused-now symbols may stay.
- Those removals were declined. `Issue` and `IssueOut` stay frozen.
- `SourcePrecedence.known_sources_present` remains an open contract note.

No contract files were edited.

