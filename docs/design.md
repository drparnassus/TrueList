# TrueList design

This document records the design decisions for Track 3. It is the source of truth for product behavior. Implementation sequencing lives in [implementation-plan.md](implementation-plan.md). Standing agent rules live in [../AGENTS.md](../AGENTS.md).

## Product

**TrueList** is a property-data desk for a manager who cannot trust incoming listing feeds.

- Track: 3, Messy Property Data
- One deployed URL
- No login wall during the private build. Submission may later add a login wall only with a demo account.
- The product takes messy property CSVs in and produces data people can trust, with a record of what was fixed, what was flagged, and what a human still needs to decide

Core flow:

1. Import a CSV through the UI.
2. Read one report: what arrived, what was coerced, what was flagged, what needs a decision, and quality by source.
3. Work the review queue: approve, reject, or edit. Changes persist.
4. Open any record or duplicate cluster and see history: who or what changed it, from what, to what, and why.
5. Export the trusted set as CSV.

## Design stance

TrueList is a general cleaning system. It must handle predictable classes of messy tabular property data, including files the challenge did not provide.

The challenge seed file is a development fixture and a demo import. It is not a list of values to hardcode. Rules operate on field types, formats, distributions, and cross-record agreement. They do not key off a specific price, square footage, city typo, or row id from the sample.

Optional Track 3 extras are deferred in the v1 UI. They are not deferred in the data model. Each extra should later be a new view, rule pack, matcher, or import action on top of the same stored objects.

## Stack

| Layer | Choice |
| --- | --- |
| Frontend | React + TypeScript |
| Styling | Tailwind CSS |
| Frontend build | Vite |
| Backend | Python + FastAPI |
| Communication | REST API |
| Database | Neon PostgreSQL |
| Database ORM | SQLAlchemy |
| Hosting | AWS Lambda |
| Lambda adapter | Mangum |
| Backend testing | pytest |
| Version control | GitHub |
| CI/CD | GitHub Actions |

This stack was chosen for fit with the target company's internal stack, build speed, and $0 deployment cost.

### Hosting decisions

- GitHub Actions builds the Vite app and copies `frontend/dist` into the Lambda package.
- FastAPI serves the SPA and `/api/*` from one Lambda.
- Use a Lambda Function URL, not API Gateway.
- During the private build, the Function URL uses `AWS_IAM`. Callers must sign requests. A normal browser click cannot open it.
- Keep the GitHub repository private until submission. Share it with evaluators if it stays private.

### Private build and later submission

Keep the repo and Function URL private while building.

The challenge floor still needs a URL that works when clicked, and a public or shared repo. Before submission, choose one of these with explicit approval:

- Share the private repo, then switch the Function URL to public `NONE` auth so evaluators can click one URL.
- Share the private repo, keep a clickable URL, and add an app login wall with a demo account.

Do not make the repo or Function URL public until that submission step is approved.

### Cost decisions

At challenge scale, monthly cost should stay $0:

- Neon free tier
- Lambda free tier
- Function URL
- GitHub Actions on a private repo, using the included free compute allowance
- No paid auth, queue, or object store

### Neon and Lambda

- Use the Neon pooled connection string.
- Use short-lived SQLAlchemy connections.
- Do not keep a long-lived pool in the Lambda process.

## Architecture

```mermaid
flowchart TD
  Upload[CsvUpload] --> Stage[StagedImport]
  Stage --> Coerce[TypedCoercion]
  Coerce --> Validate[RuleEngine]
  Validate --> Match[MatchEngine]
  Match --> Merge[MergePolicy]
  Merge --> Queue[ReviewQueue]
  Merge --> Canonical[CanonicalProperties]
  Validate --> Audit[AuditEvents]
  Merge --> Audit
  Queue --> Audit
  Canonical --> Export[TrustedExport]
  Canonical --> Metrics[QualityMetrics]
```

Pipeline stages are separate modules with stored inputs and outputs. A later feature plugs into a stage. It does not scrape UI state.

Proposed layout:

- `frontend/`: Vite React app
- `backend/app/pipeline/`: coerce, validate, match, merge
- `backend/app/rules/`: default rule pack loaded as data
- `backend/tests/`: pytest for error types and policies
- `data/`: seed fixtures only
- `docs/`: design and implementation docs
- `README.md`, `AI_LOG.md`, `DECISION_LOG.md`: challenge deliverables, written later

Challenge pack files under `intern-build-challenge-main/` stay local and gitignored.

## Schema contract

Import is driven by a field catalog, not by column positions in the sample file.

Each field declares:

- name and required or optional
- type: string, enum, integer, decimal, money, area, date, zip, state, source
- normalizers
- validators
- merge role: identity, physical, listing, estimate

v1 catalog matches the challenge property fields, including messy-only `record_id` and `listed_date`. Extra columns are kept on the raw row. Missing required headers fail the import before any canonical write.

This lets a later file add a column or change value formats without rewriting the product around one CSV.

Estimate fields (`arv_estimate`, `repair_estimate`, `rent_estimate_monthly`) stay labeled as estimates. Cleaning may normalize them. The UI must not present them as facts. v1 does not add investor math. If the product later depends on those estimates, the user must be able to see that they are estimates and change the assumptions.

## Predictable error types

The engine classifies problems by type. The seed file is used to prove the types, not to enumerate bad values.

### Schema and file errors

- empty file, unreadable CSV, duplicate headers, missing required headers
- extra columns: retain, do not fail
- blank rows: skip and count

### Format and coercion errors

- surrounding whitespace, inconsistent casing
- money with symbols, separators, or trailing decimals
- numbers with units or thousands separators
- mixed date encodings
- ZIP+4 versus 5-digit ZIP
- enum and source labels that differ only by case, spacing, or punctuation

### Missing values

- null, empty, or whitespace-only required or important fields

### Structurally invalid values

- parse failure after coercion
- ZIP that is not 5 or 9 digits
- state that is not a 2-letter code
- impossible calendar date
- negative or zero values on fields that cannot be negative or zero
- enum value still unknown after normalization

### Suspicious values

- truncated identifiers, such as a ZIP shorter than 5 digits
- ambiguous dates where more than one parse is legal
- statistical outliers versus the current import and versus peer groups such as city + property type, when the group is large enough
- cross-field inconsistency, such as list price far from ARV, or price per sqft far from peers
- disagreement inside a duplicate cluster

### Identity errors

- exact duplicate rows
- same house under normalized address variants
- unreliable source ids that collide across different houses
- near-duplicates that share a blocking key but not an exact normalized address

A missing ZIP is not the same class of problem as a tiny list price. Missing or structurally invalid values are handled differently from suspicious values. A tiny price is suspicious or invalid because it fails a money rule or an outlier rule, not because the code contains a sample literal.

## Rule engine

Rules are data. v1 loads a default pack from `backend/app/rules/`. Each rule has an id, field or field set, severity, action, and parameters.

Actions:

- `coerce`: format-only change, high confidence, auto-applied, audited
- `flag`: keep the working value, mark suspicious, include in the report
- `review`: create a queue item; record stays out of the trusted export until resolved
- `reject_import`: file-level failure; canonical data unchanged

Severity examples, all parameterized:

- money parse and bounds
- area parse and bounds
- `year_built` relative to current year
- ZIP pattern
- outlier method: MAD or IQR, with a minimum sample size
- ratio checks: `list_price` vs `arv_estimate`, price per sqft
- required vs optional missing fields

Default bounds are residential policy. They are stored with the rule pack and documented in the decision log. They are not copied from outliers observed in the sample file. Changing a threshold later is a config change.

Money bounds, area bounds, statistical outliers, and the list-price ratio checks use `review`. Those records stay out of the trusted export until a reviewer resolves them. Missing important fields and unresolved city-spelling disagreements still use `flag`.

That is the hook for rules a non-engineer can read and adjust: v1 stores readable rule definitions; a later UI edits the same records. v1 exposes the active pack read-only.

### City, source, date, and ZIP handling

City and source cleanup is general:

- always trim and case-fold
- source labels normalize by slug
- alias maps live in the rule pack
- unknown sources are kept as cleaned labels
- city: trim and case, then alias map, then majority spelling among records that share state + ZIP when a majority exists; otherwise flag unusual spellings instead of forcing a closed city list from the sample

Dates:

- accept ISO and year-first forms
- if one component is greater than 12, that parse is forced
- if both day/month parses are legal, do not guess; send to review
- impossible dates are invalid

ZIP:

- keep ZIP+4 on the raw or original value as needed
- store 5-digit ZIP as canonical when the value is valid
- missing ZIP is missing
- wrong-length ZIP is invalid or suspicious according to the rule pack, not according to sample literals

## Matching and merge

Matching is a strategy interface: blocking keys in, candidate pairs with score and reason out.

v1 matcher:

- do not trust inbound property `id` as identity
- normalize address tokens and street suffixes
- exact cluster on normalized address + state
- weaker candidates on address + ZIP, or high token overlap, go to review rather than auto-merge

Later AI or fuzzy matching adds another strategy that writes the same candidate-pair records. Human confirmation already exists because weak matches enter the review queue.

Merge policy is field-aware and source-aware, also from the rule pack:

- identity and physical fields prefer more authoritative sources
- listing fields prefer more current market sources
- missing or invalid values fall through to the next valid source
- if cluster members agree after coercion, auto-merge
- if a cluster value is a statistical or structural outlier versus its peers, discard that candidate and audit why
- if two valid values still disagree, create one review item for the cluster

Default source precedence, stored in the rule pack so it can change without code edits:

- Identity and physical fields (`address`, `city`, `state`, `zip`, `beds`, `baths`, `sqft`, `year_built`, `lot_sqft`): County Records, then Legacy System, then Partner Feed, then Agent Listing, then Manual Entry
- Listing fields (`list_price`, `status`, `days_listed`, `listed_date`): Partner Feed, then Agent Listing, then Manual Entry, then Legacy System, then County Records

Unknown sources rank after known sources unless the rule pack says otherwise.

Duplicate clusters are stored as entities with member records and per-field candidate values. v1 can review them as queue items. A later side-by-side merge view reads the same cluster object. Raw rows are never dropped; merged losers stay linked to the cluster.

## Canonical data, imports, and rollback readiness

Stored objects:

- `rule_packs` and `rules`: versioned definitions used by an import
- `imports`: file metadata, status, rule-pack version, summary metrics
- `raw_records`: original values, immutable
- `records`: coerced working copy, issue list, disposition
- `match_clusters` and `match_candidates`: grouping and scores
- `properties`: trusted canonical house
- `review_items`: human decisions, persisted
- `audit_events`: actor, entity, field, old, new, reason, import id, timestamp
- `quality_snapshots`: per import and per source

Raw stays immutable. Canonical updates happen only through the pipeline or a persisted review action.

Import isolation:

- stage and validate the file first
- failed imports never touch canonical properties
- successful imports write a new batch
- reviewer edits on canonical rows are not silently overwritten by a later import; conflicts become review items

Rollback later: because raw rows, import ids, and audit events are retained, rollback is an import action that restores the previous canonical state from events or a snapshot. v1 keeps import history and does not ship the rollback button.

## Quality score

v1 stores counts by problem type, before and after, and a 0-100 score per import and per source.

Score definition: share of expected fields that are present, valid, and not in open review.

Managers can compare sources on one import. Later trend views read `quality_snapshots`. No remodel is required.

## Screens in v1

- Import and latest report, including quality by source
- Review queue with approve, reject, or edit
- Property list and detail with audit timeline
- Cluster members visible on the review item, even before a full side-by-side merge UI
- Export trusted CSV
- Import history list
- Mobile layout: stacked report, full-width actions, no hover-only controls

## API

- `POST /api/imports`
- `GET /api/imports` and `GET /api/imports/{id}`
- `GET /api/review-items`
- `POST /api/review-items/{id}/approve|reject|edit`
- `GET /api/clusters/{id}`
- `GET /api/properties` and `GET /api/properties/{id}`
- `GET /api/exports/properties.csv`
- `GET /api/rules` read-only in v1, so the active pack is inspectable

## Tests

pytest covers error types and policies. Seed rows may appear as fixtures. Assertions must not depend on a closed list of sample bad values.

Required coverage:

- coercion: currency, units, separators, casing, whitespace
- dates: unambiguous, forced DMY/MDY, ambiguous, impossible
- ZIP: 5-digit, ZIP+4, missing, wrong length
- missing vs invalid vs suspicious, using generated values
- outliers: a generated tiny or huge number in an otherwise normal cohort goes to review and stays out of the trusted export
- matching: suffix and case variants cluster; same unreliable id with different addresses does not
- merge: cluster consensus beats a single outlier; two valid disagreements open review
- import guard: bad headers leave canonical rows unchanged
- rule pack: changing a threshold changes the outcome without code edits

## Optional extras later

- Quality score by source: already stored; add trend charts by source over imports
- Side-by-side merge: add a cluster compare screen over `match_clusters` and candidate values
- Readable rules: add a rules page over the existing rule pack
- Import rollback: add a restore action over import batches and audit events
- AI near-duplicate matching: add a matcher strategy that writes `match_candidates` for human confirmation

## Out of scope for v1

- Login and user accounts
- Hand-cleaning the seed file
- Hardcoded fixes for sample outlier values
- AI-assisted matching
- Non-engineer rules editor
- Import rollback button
- Full side-by-side merge screen
- Investor calculations such as cap rate or cash-on-cash
- Serving the frontend from a second host

## Requirement coverage

- Import through the product, before/after counts by problem type, explainable dedupe, persisted review, export, tested rules
- Deployed URL, end-to-end flow, persistence across refresh and redeploy, mobile layout. During the private build the Function URL is IAM-authenticated; submission later needs a clickable URL.
- Auditability on coerce, merge, and review
- Unseen-file ready: schema contract, typed pipeline, rule pack, no sample-value hardcoding
- Optional extras deferred in UI, not in data model
