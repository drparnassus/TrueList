# TrueList

TrueList is a property-data desk for a manager who cannot trust incoming listing feeds. It takes messy property CSVs and produces a trusted set, with a record of what was fixed, what was flagged, and what a human still needs to decide.

**Live URL:** https://3tlucfdvcxa6seyatsbejjuxeq0fmehv.lambda-url.us-east-2.on.aws/
**Track:** 3, Messy Property Data
**Video walkthrough:** https://youtu.be/RPHXpzJ83_g

## The problem

A property company receives listing data from several sources. The same house can arrive more than once, with different prices, city spellings, ZIP codes, dates, and square footage. Teams stop trusting the feed, so every meeting starts by arguing about whose numbers are right.

The job is to import that messy file through a product, show what arrived and what changed, hold the decisions a human should make, and export data people can use.

## What I built

A first-time user can follow this path on the live URL or a local run:

1. Open **Import**. Choose a CSV and click **Import file**. Required headers are `address`, `city`, `state`, `zip`, `list_price`, and `source`. Other catalog columns are optional. Extra columns are kept. A file with missing required headers fails before any trusted row is written.
2. Read the latest report: rows arrived, coerced, flagged, needs decision, trusted, rejected, quality score, before-and-after counts by problem type, and quality by source.
3. Open **Review**. Approve, reject, or edit an item. Cluster members stay visible on the item. Those decisions persist after refresh.
4. Open **Properties**, then a house, to see canonical values, estimate labels, cluster members, and the audit timeline: who or what changed a field, from what, to what, and why.
5. Open **History** to revisit an earlier import report.
6. Click **Export trusted CSV** to download the current trusted set.

The live demo already has the challenge sample file imported. After that import, the trusted list and the trusted export both contain 39 houses. Unresolved price, area, ZIP, date, and disagreement items stay in review and stay out of that export.

## Key decisions

The full write-up is in [docs/DECISION_LOG.md](docs/DECISION_LOG.md). The three decisions that shape the product most:

1. **Classify problems by type, then choose an action.** Format-only cleanup is coerced and audited. Missing, invalid, suspicious, and identity problems are handled differently. Money bounds, area bounds, outliers, ratio checks, truncated ZIPs, ambiguous dates, and unresolved disagreements go to review and stay out of the trusted export until a person resolves them.
2. **Keep cleaning rules in a versioned rule pack.** Thresholds, alias maps, source precedence, and matcher settings live in `backend/app/rules/default_pack.json`. Changing a bound is a pack edit. The API and UI call the pipeline; they do not recode those rules.
3. **Do not trust inbound property ids, and do not guess identity.** Exact duplicates cluster on normalized address plus state. Weaker candidates go to review. When cluster members disagree after coercion, one review item is opened instead of silently picking a winner.

## Architecture

| Layer | Choice |
| --- | --- |
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | Neon PostgreSQL, SQLAlchemy |
| Hosting | AWS Lambda with a Function URL, Mangum adapter |
| CI/CD | GitHub Actions |

One Lambda serves the built SPA and `/api/*` from a single URL. GitHub Actions runs pytest, builds the frontend, packages the Lambda zip, and deploys `main`. Deploy updates function code and runtime settings. Function URL auth and the public invoke policy are administrator-managed and are left unchanged by deploy.

At this challenge scale, monthly hosting cost is $0 on the Neon free tier, Lambda free tier, Function URL, and GitHub Actions included minutes.

```mermaid
flowchart LR
  Browser[Browser] --> Lambda[Lambda Function URL]
  Lambda --> FastAPI[FastAPI SPA and API]
  FastAPI --> Pipeline[Stage coerce validate match merge]
  Pipeline --> Neon[Neon PostgreSQL]
  FastAPI --> Neon
```

Pipeline stages store their inputs and outputs. Raw rows stay immutable. Canonical updates happen through the pipeline or a persisted review action. A failed schema import leaves trusted properties unchanged.

## Running locally

Prerequisites: Python 3.14, Node.js 22, bash, and a Neon PostgreSQL database. On Windows, use Git Bash.

```bash
git clone https://github.com/drparnassus/TrueList.git
cd TrueList

python -m pip install -r backend/requirements.txt

cd frontend
npm install
cd ..

cp .env.example .env
```

Edit `.env` and set `DATABASE_URL` to the Neon pooled connection string. Use the variable name only in docs and examples. Do not commit `.env`.

Start the API from the repo root:

```bash
bash scripts/run-backend.sh
```

In a second terminal, start the SPA:

```bash
bash scripts/run-frontend.sh
```

Open http://localhost:5173. Vite proxies `/api` and `/health` to http://127.0.0.1:8000. The health check is `GET /health`.

The challenge seed CSV is not in this repository. Import any property CSV that includes the required headers. The API creates tables on startup.

Optional: after `npm run build` in `frontend/`, FastAPI can also serve the built SPA at http://127.0.0.1:8000/.

These local commands were checked on this machine: backend dependencies import, `bash scripts/run-backend.sh` serves `/health` and `/api/rules`, the Vite app at http://localhost:5173 proxies `/health` and `/api/*`, and `GET /api/exports/properties.csv` returns the trusted CSV.

## Tests

From the repo root:

```bash
bash scripts/test.sh
```

That runs `python -m pytest -q`. Tests use SQLite and do not need Neon. The current suite is 82 passing tests.

They cover:

- CSV schema failures, extra columns, and blank rows
- coercion of money, units, separators, casing, whitespace, dates, and ZIPs
- missing versus invalid versus suspicious values, using generated data
- outliers, money and area bounds, and ratio checks going to review and staying out of export
- matching on address variants, and colliding inbound ids that do not merge different houses
- merge consensus, source precedence, and disagreement review
- import isolation, persisted review actions, trusted export, and read-only rules
- Lambda health handling and SPA serving when a frontend build is present

## AI usage

- AI log: [docs/AI_LOG.md](docs/AI_LOG.md)
- Decision log: [docs/DECISION_LOG.md](docs/DECISION_LOG.md)
- Exported AI interaction history: [docs/ai_history/](docs/ai_history/)

## Known limitations

- There is no login. Anyone with the live URL can import, review, and export.
- The challenge seed CSV is gitignored with the rest of the local challenge pack, so a fresh clone does not include that file.
- Missing important fields, including a blank ZIP, still use `flag`. Flagged records can remain in the trusted export.
- Per-source quality scores are per source. The before-and-after problem-type counts on those source rows still copy the import-wide counts.
- Unknown source labels are stored from slug title case, so a spaced unknown label can keep an underscore. Concatenated known labels can miss the alias map and lose source precedence.
- Exact matching keys on normalized address plus state. City is not part of that key.
- MAD outlier detection can miss a tiny value when a few huge values inflate the spread. Bounds and ratio checks still catch many of those rows, and those checks go to review.
- The import report `trusted_count` stays at the import-time snapshot after later review actions. The open-review count is live.
- The Properties list defaults to all houses. Export is trusted only. Search matches address, city, and ZIP. The search placeholder also mentions source, but source is not part of that search.
- A rule-pack change does not rewrite records from an earlier import. Existing rows keep the actions and trust flags stored at import time until the file is imported again.
- v1 has no rollback button, no side-by-side merge screen, no rules editor, and no AI matcher. Those extras were left as later views on the stored import, cluster, rule-pack, and candidate objects.
- Estimate fields are labeled as estimates. v1 does not add investor math.
