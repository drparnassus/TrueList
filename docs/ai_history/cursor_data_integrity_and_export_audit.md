# Data integrity and export audit
_Exported on 12/22/2026 at 15:03:17 CST from Grok Build (3.35.11)_

---

**User**

You are AgentR. Follow AGENTS.md.

I tested the deployed app myself and noticed some questionable values in the trusted CSV export, including extreme prices and square footage. Please investigate whether these were properly flagged and whether they should have been sent to review instead.

I'm also concerned about matching properties with identical street addresses in different cities, incorrect source normalization affecting source precedence, and per-source quality reports using import-wide counts.

Check whether the UI accurately reflects what's stored in the database and what's included in the CSV. I want to make sure the reports, review queue, property records, and export aren't contradicting each other.

Look for other related data-integrity problems while you're at it. Explain what you find, distinguish actual bugs from questionable design decisions, and recommend fixes and tests. Prioritize the issues that matter most to the core product.

Do not hardcode fixes for the sample data or expand the project scope. Report your findings and wait for my approval before changing anything.

---

**Grok Build**

I'll start by reading the design, progress log, and implementation plan, then investigate the data-integrity issues you flagged without changing any files.

This review is scoped to data integrity across the pipeline, reports, review queue, properties, and export. I’ll inspect the rule pack and those code paths next, then compare them with live app data.

The code paths for flags, matching, sources, and quality are in place. Next I’ll compare those rules with the live stored data, review queue, properties, and export.

The extreme prices and square footage in the trusted export were flagged. They were not sent to review, and flagged rows still count as trusted, so they stay in the CSV. I did not change any files.

I checked the live app, stored API data, and the pipeline. Current counts line up: **60 trusted properties, 60 export rows, 79 open reviews**. The contradictions are about what “trusted” and “flagged” mean, plus a few real data bugs.

## What matters most

### 1. Extreme values were flagged, then exported anyway

On the live trusted export:

- List prices **$12** and **$1,200** are below the pack bound of $10,000.
- List price **$9,999,999** is inside the pack max of $20,000,000, and was flagged as an outlier and ratio problem.
- Square footage **120** and **45,000** are outside the pack bounds of 200–20,000.

Those rows have `flag` issues on the stored cluster members. The Houston house with list price $12 is marked **Trusted** in the UI, has no review item, and is in the CSV. The review queue’s 79 open items are truncated ZIPs, ambiguous dates, field conflicts, and one import conflict. There is no queue item for price or square footage.

This follows the current rule pack: `money_bounds_*`, `area_bounds_*`, `outlier_numeric`, and the ratio rules all use `flag`. Design says `flag` keeps the value and reports it, while `review` holds the record out of the trusted export. `_trusted_disposition()` also treats `FLAGGED` as trusted.

That is a policy choice, and it fights the product goal of a trusted set. Truncated ZIPs were already moved from `flag` to `review` for the same reason. These bounds and outlier rules should get the same treatment. Do not hardcode the sample prices or areas; change the pack actions and add generated-value tests.

A related detection gap: import-wide MAD did **not** flag $12 or 120 sqft, because a few huge values inflated the spread. Bounds and ratio checks still caught those rows. A value just inside the bounds could slip through MAD on a wide file.

### 2. Per-source quality counts are import-wide copies

Every source on the latest report stores the same `counts_before` / `counts_after` as the whole import: coercion 2145, missing 59, suspicious 231, identity 97. The scores do differ by source, so the score math is per source. The problem-type counts are not.

This is a bug. Design asks for counts and a score per import **and** per source. The Import screen currently shows only source name, record count, and score, so the UI is not displaying the copied counts. The stored report and `quality_snapshots` are still wrong.

### 3. Source normalization leaves `Agent_spreadsheet` and can break precedence

Known labels such as `LEGACY` and `county_records` normalize correctly. Unknown labels do not stay readable: the catalog slugs first, then title-cases the slug, so `Agent spreadsheet` is stored as **`Agent_spreadsheet`**. That label appears on the report, review cluster, properties, and export.

Merge precedence matches the canonical strings exactly. A known source written without a separator, such as `CountyRecords`, becomes `Countyrecords`, misses the alias map, and ranks last. I confirmed that locally: County Records then loses identity/physical precedence to Partner Feed.

This is a bug in source cleanup, and it can change which source wins a merge.

### 4. Same street in different cities is a matcher gap, not a live silent merge

The v1 matcher auto-clusters on normalized address + state. City is not part of that key. I reproduced same street, same state, different cities: the rows auto-cluster, then city/ZIP disagreement opens a field-conflict review, so they stay out of the export unless someone approves.

On the current live data I found **no** cluster whose members disagree on city or state, and no two canonical properties with the same normalized street in different cities. So this file did not silently merge different cities into the trusted CSV.

The frozen matcher config is address + state. Treating city disagreement as a weak match instead of an auto-merge would be a contract change. Same street, different state, and different ZIP currently produces neither an auto-merge nor a weak-match review.

## UI, database, and CSV

These currently agree:

- Latest report: 187 rows, 36 flagged, 79 need a decision, 60 trusted, score 31.4
- Review queue: 79 open items
- Trusted properties: 60
- Export: 60 rows, same ids as trusted properties

These do not tell the same story:

- The report’s **Flagged 36** and **Trusted 60** overlap. Those 36 flagged houses are inside the trusted count and the CSV.
- Property detail badges the $12 house **Trusted**. The flags are only in the cluster issue list, mixed with coercion notes.
- The CSV has no flag or issue columns.
- The Properties list defaults to **All** (120 houses, including 60 held). The export is trusted only.
- `GET /api/imports/{id}` refreshes the live open-review count, but `trusted_count` stays at the import-time snapshot. After later approvals, the report and the export can drift.

One older property is still held because a reviewer edit blocked a later import. That matches the import-conflict rule. It is not in the export.

## Other related integrity issues

- **Six trusted export rows have a blank ZIP.** Missing important fields are `flag`, so they stay exportable.
- **Quality score** treats a record in open review as failing every quality field. That matches a strict reading of “not in open review,” and it is why the score is 31.4.
- **Coerce audits** record changes such as `Beds: 3 → 3` because the original string is compared with the typed value. History is noisier than the actual change.
- The Properties search box says it searches source. The API searches address, city, and ZIP only.

## Recommended fixes and tests

Approve only the items you want. I will not edit until you say so.

1. **Highest priority:** change pack actions for money bounds, area bounds, outliers, and the two ratio rules from `flag` to `review`. Keep flagged-or-review records out of the trusted export until resolved. Tests: generated tiny and huge prices/areas, inside and outside bounds, stay out of the CSV until review; changing the pack action changes the outcome.
2. Compute per-source `counts_before` / `counts_after` from that source’s issues only. Test: two sources with different issue mixes get different counts.
3. Normalize sources from the cleaned label, not the slug’s title case. Add aliases or separator-insensitive matching so known sources still hit precedence. Tests: `Agent spreadsheet` stays readable; `CountyRecords` still ranks as County Records; messy labels still pick the right merge winner.
4. Decide whether city belongs in identity. If yes, do not auto-merge same street + state when cities differ; send a weak-match review. That changes the frozen matcher keys, so it needs an explicit contract decision.
5. After the trust-policy change, show a flag/held state on property list and detail, and keep report trusted count live after review actions. Test: trusted property count, export row count, and report trusted count stay equal after approve/reject.

I can append the AgentR review entry to `docs/progress.md` after you approve that log update.

---

**User**

only issue 1. Only address the trust policy for now. Change the money bounds, area bounds, outlier and ratio rule actions to review, rather than flag. Add targeted regression tests. Don't change the architecture or matching contracts. Tell me what needs to happen for the existing imported data to reflect the updated rules before making any database changes. Document the remaining findings as known limitations.

---

**Grok Build**

I’ll change only the trust policy: those rule actions move from flag to review, with regression tests. Existing imported rows stay untouched until you decide how to refresh them.

The pack actions are the trust policy. I’ll switch those rules to review, add regression tests, and leave matching and stored import data unchanged.

Money bounds, area bounds, outliers, and the two ratio checks now go to **review**. Those records stay out of the trusted export until someone resolves them. Matching contracts and architecture are unchanged. Pytest: **82 passed**. The database was not touched.

The default pack is now version `1.0.1`. Missing important fields and unresolved city-spelling disagreements still use `flag`.

## Existing imported data

The live and local databases still hold the previous import. Those rows were written under the old `flag` actions, so the current trusted export will keep showing the extreme prices and square footage until the pipeline runs again.

Do this only after you approve it:

1. Put the new pack on the running app. Locally that means the API process is using this code. The public Function URL still serves the previous deploy until you ask to push and redeploy.
2. Re-import the CSV through the Import screen so validation, review items, trust flags, and the export are rebuilt from pack `1.0.1`.
3. Leave reviewer-edited houses alone unless you want them rewritten. A later import opens an import-conflict review instead of silently overwriting those rows.
4. Use a TrueList table reset only if you want a clean slate. That is optional, and I have not done it.

A review edit is not a safe backfill. Revalidation would rewrite issues with the new actions, but it would not create the missing review-queue items.

I have not reset Neon, re-imported, committed, or redeployed.

## Known limitations

These remain open from the review:

- Per-source quality counts still copy the import-wide problem-type counts. The scores themselves are per source.
- Unknown sources can be stored as `Agent_spreadsheet`. Concatenated labels such as `CountyRecords` can miss the alias map and lose source precedence.
- Exact matching still keys on normalized address + state. City is not part of that key.
- MAD can miss a tiny value when a few huge values inflate the spread. Bounds and ratio checks still catch many of those rows, and those checks now go to review.
- Missing important fields, including a blank ZIP, still use `flag` and can stay in the trusted export.
- Import report `trusted_count` stays at the import-time snapshot after later review actions. The open-review count is live.
- The Properties list defaults to all houses, while export is trusted only. Search does not include source, despite the placeholder.

---

**User**

Approved. Commit and push the fixes, verify successful deployment, reset only the disposable TrueList demo tables, and re-import the sample CSV through the public UI. Verify that unresolved price and area anomalies no longer appear in the trusted export. Confirm the public URL still works and record the results.

---

**Grok Build**

I’ll commit and push the trust-policy fixes, confirm the deploy, then reset only the TrueList demo tables and re-import through the public UI.

TrueList tables are empty. Next I’ll confirm the public app still loads, then re-import the sample CSV through the Import screen.

---

**User**

<timestamp>Tuesday, Dec 22, 2026, 2:58 PM (UTC-6)</timestamp>
<system_notification>
The following task has finished. If you were already aware, ignore this notification and do not restate prior responses.

<task>
kind: shell
status: success
task_id: 574567
title: Analyze live API report, properties, export
tool_call_id: call-122f53a4-ff88-42ed-8be2-547a4d8bce28-37
fc_29fbfefa-e234-9e2b-bf16-1c5a74403398_0
</task>
</system_notification>
<user_query>Briefly inform the user about the task result and perform any follow-up actions (if needed). If there's no follow-ups needed, don't explicitly say that.</user_query>

<timestamp>Tuesday, Dec 22, 2026, 2:58 PM (UTC-6)</timestamp>
<system_notification>
The following task has finished. If you were already aware, ignore this notification and do not restate prior responses.

<task>
kind: shell
status: success
task_id: 574567
title: Analyze live API report, properties, export
tool_call_id: call-122f53a4-ff88-42ed-8be2-547a4d8bce28-37
fc_29fbfefa-e234-9e2b-bf16-1c5a74403398_0
</task>
</system_notification>
<user_query>Briefly inform the user about the task result and perform any follow-up actions (if needed). If there's no follow-ups needed, don't explicitly say that.</user_query>

---

**Grok Build**

The earlier live-API analysis finished. I’ll check that result, then continue verifying the re-import and trusted export.

The trust-policy deploy is live, the demo tables were reset, and the sample CSV was re-imported through the public UI. Unresolved price and area anomalies are held for review and no longer appear in the trusted export.

**Deploy.** Commit `34deeea` is on `origin/main`. GitHub Actions run [51165817066](https://github.com/drparnassus/TrueList/actions/runs/51165817066) succeeded. The live pack is `1.0.1`, with money bounds, area bounds, outlier, and ratio checks set to `review`.

**Reset and re-import.** Only the TrueList tables were truncated. After the reset they were empty. The sample CSV was uploaded on the public Import screen. The report shows 187 rows, 255 open reviews, and 39 trusted houses under pack `1.0.1`.

**Trusted export.** The export has 39 rows and matches the trusted property list. Those rows stay inside the pack money and area bounds, and list-price/ARV ratios stay inside the pack range. 42 houses with open price or area reviews are untrusted and absent from the export. On the Properties screen, those held houses stay out of the Trusted filter.

**Public URL.** [The Function URL](https://3tlucfdvcxa6seyatsbejjuxeq0fmehv.lambda-url.us-east-2.on.aws/) still returns 200 for `/` and `/health`. Import, Review, Properties, and Export trusted CSV all loaded.

Results are recorded in `docs/progress.md`. That log update is local until you ask to commit it.

---

**User**

commit the progress 

---

**Grok Build**

I'll inspect the working tree and recent commit style, then commit only the progress log.

Committed `docs/progress.md` as `6a4b6aa` (`Record trust-policy deploy, demo reset, and re-import results.`).

The working tree is clean. `master` is 3 commits ahead of `origin/main` and has not been pushed.

