# Track 3 requirements list
_Exported on 12/22/2026 at 13:31:01 CST from Grok Build (3.35.11)_

---

**User**

PLease study the intern build challnge filesl;. go through themm all except for tracks 1 and 2. i iwll be doping track 3. i want a single list of requirements for the test. some will be on the t3 md and some will be in the project repo md, there might be more elsewhere to i havent; looked.

---

**Grok Build**

I'll start by mapping the challenge files and reading everything except tracks 1 and 2, then compile one Track 3 requirements list.

The repo is small: one challenge pack plus templates. I’ll read the Track 3 brief, project READMEs, data notes, and submission templates next.

The challenge pack looks complete. I’ll check for a zip or any extra files outside that folder so nothing required is missed.

I read every challenge file except tracks 1 and 2: the project `README.md`, Track 3 brief, data README, both CSVs, the clean JSON, and all four templates. There is no extra spec elsewhere in this workspace. Below is one combined requirements list for Track 3.

Sources: `README.md` (project), `tracks/03-messy-property-data.md`, `data/README.md`, the seed files, and `templates/*`.

---

## Required product

1. **Pick Track 3** and name it in the submission: Track 3, Messy Property Data.
2. **Build a system**, not a cleaned file. Do not hand-clean `messy-properties.csv` and submit the result. They may run the product on data you have not seen.
3. **Import the messy file through the product**, not by editing code.
4. **Take messy property data in and produce data people can trust**, with a clear record of what was fixed, what was flagged, and what a human still needs to decide.
5. **Report what the product found**: counts by problem type, before and after.
6. **Detect and handle duplicates** with a rule you can explain.
7. **Put records that need a human decision in a review queue.** A human can approve, reject, or edit, and that action persists.
8. **Export clean data.**
9. **Keep a record of every change**: who or what changed it, from what, to what, and why.
10. **Treat validation, dedupe, human review, and auditability as core concepts.** A missing ZIP is not the same as a price of $12.
11. **Ship one core user flow that works end to end.**
12. **Use real persistence.** Data survives a page refresh and a redeploy. Hardcoded screens do not count.
13. **Deploy a working URL.** Local-only does not count. No login wall unless you provide a demo account.
14. **Make the layout usable on mobile.**
15. **Test the core logic**, specifically validation or dedupe rules (the data rules for this track).
16. **Use synthetic data only.** Seed data, generated data, or both. No real personal data.
17. **If you generate extra data, explain how in the decision log.**
18. **If the product depends on estimates** (ARV, repair, rent), show that they are estimates and let the user change the assumptions.
19. **Build it during your 24 hours.** Libraries, templates, and AI-generated code are allowed. A pre-built project is not.
20. **Any stack and any host are allowed.**

---

## Required repo and docs

21. **Public or shared repo** with a README a stranger can follow.
22. **README contents** (from `README_TEMPLATE.md`):
    - One sentence: who this is for and what it helps them do
    - Live URL, track, video walkthrough
    - The problem, in your own words
    - What you built: core flow, step by step, what a first-time user should click
    - Key decisions: link to the decision log, summarize the top three
    - Architecture: stack, database, hosting, why, monthly cost at this scale
    - Running locally: exact commands, env var names only (never values)
    - Tests: how to run them, what they cover
    - AI usage: link to AI log and exported history
    - Known limitations
23. **Filled one-page AI log** in the repo, from `templates/AI_LOG.md`:
    - Every AI tool, model, or harness, and what each was for
    - Three prompts that mattered, with intent and what you did with the output
    - At least one concrete example of the AI being wrong, how you caught it, and what you changed
    - How you verified the work
    - What you did without AI
    - Link or path to full AI history for every tool
24. **Filled one-page decision log** in the repo, from `templates/DECISION_LOG.md`:
    - User and problem, in your own words
    - Five decisions, each with options and why
    - At least one product decision, one technical decision, and one hosting decision
    - Assumptions, and how the product would change if they were wrong
    - What you cut, and why
    - What broke, or what you checked if nothing broke
    - Hosting and cost, and what breaks first at 1,000 users
    - Next three things you would do, in order, and why
25. **Share AI interaction history** from every AI tool used. Export or share link. If a tool cannot export, put screenshots or a transcript in the repo.
26. **If the brief does not specify something, decide, write the decision down, and move on.**

---

## Required submission package

Send all of this in one message or form:

27. Name, email, resume or LinkedIn
28. Track number and name
29. Deployed URL, plus demo login if needed
30. Repo URL
31. Video walkthrough URL, 3 to 5 minutes (unlisted YouTube, Loom, or similar)
32. AI interaction history for every tool
33. AI log and decision log in the repo
34. Start and end time of the 24 hours, with timezone
35. Roughly how many hours you actually worked

Incomplete submissions score lower. If something broke, submit anyway and explain it in the decision log.

---

## Required video

36. **3 to 5 minutes**, screen recording with voice, live on the deployed URL (not slides):
    1. User and problem, in your own words (~30 seconds)
    2. Core flow, live
    3. One decision you are proud of, and one thing you cut
    4. One place the AI was wrong and how you caught it
    5. What you would build next

---

## Time and originality

37. **24 hours** from when you start. Pick your own start day within 7 days of receiving the challenge.
38. **Expected effort is 4 to 6 focused hours.** More hours do not earn more points.
39. **AI is encouraged.** Any model, harness, or number of tools. You must still share the history.

---

## Decisions the brief leaves open (you must choose and document)

These are not specified. They still have to be decided:

40. Which problems you fix automatically, which you flag, and which you reject outright
41. When two sources disagree, which one wins, and whether that depends on the field
42. What “data quality” means as a number a manager can track week to week
43. How you keep a bad import from corrupting good data
44. What the product looks like (the brief says the shape is your decision)

---

## Scoring (what they grade)

45. **Concept grasp, 25.** Understand the user and problem. Logic is correct. Assumptions stated plainly.
46. **AI creativity and verification, 25.** AI did more than write code. You iterated and caught mistakes.
47. **Independence and shipping, 20.** Host, database, env vars, deploy, and fix what broke without handholding.
48. **Product judgment, 15.** Build the right 20 percent. Core flow obvious in 30 seconds.
49. **Code quality, 15.** Readable, structured, tested. Not gold-plated.

A smaller product with clear thinking beats a bigger product nobody can explain. Everything above the floor is where you stand out.

---

## Optional extras (not required)

The Track 3 brief says these are not a checklist:

50. Data quality score by source
51. Side-by-side merge view for duplicates
52. Rules a non-engineer can read and adjust
53. Import history with rollback
54. AI-assisted matching for near-duplicates, with human confirmation

“What great looks like”: a manager imports a new file and, on one screen, knows what arrived, what was fixed automatically, what needs a decision, and whether this source is getting better or worse. Every record can explain its own history.

---

## Data facts that affect the build

55. **`messy-properties.csv`**: 187 synthetic records (Track 3 says “about 200”). Problems: duplicates, inconsistent city names, bad or missing ZIPs, missing beds/baths, price and sqft outliers, mixed date formats, inconsistent casing.
56. **`properties.csv` / `properties.json`**: 30 clean listings. Reference for what “good” looks like. Same data, two formats.
57. **Messy-only fields:** `record_id`, `listed_date`.
58. **`id` in the messy set is unreliable on purpose.**
59. **Five sources** in the brief: county records, partner feeds, agent spreadsheets, legacy system, manual entry. In the messy file they appear as mixed labels such as `county_records`, `Partner Feed`, `agent spreadsheet`, `LEGACY`, `manual entry`.
60. **Clean-set sources** use labels like `Partner Feed`, `Agent Listing`, `County Records`, `Legacy System`.
61. **Valid enums in the clean set:** property type `Single Family` / `Duplex` / `Townhouse`; status `New` / `Active` / `Pending`.
62. **Messy values include:** prices like `$144,000.0`, `12`, `1200`, `9999999`; sqft like `2,630 sqft`, `120`, `45000`, or blank; ZIPs missing, 4-digit, or ZIP+4; cities like `Kansas Cty`, `Ft Worth`, `ATLANTA`, trailing spaces; dates in many formats; address casing and street-suffix variants (`Dr` vs `Drive`, `St` vs `Street`).

---

I skipped `tracks/01-investor-marketplace.md` and `tracks/02-agent-pipeline.md` as you asked. Nothing else in this folder adds requirements.

---

**User**

please create aproject proposal that will fulfillt he requiremtns. i ma giving  my own preferred stack, this is picked due how well it matches the company's internal stack, the speed of building and cost of deployment(needs to be 0) Layer	Choice
Frontend	React + TypeScript
Styling	Tailwind CSS
Frontend build	Vite
Backend	Python + FastAPI
Communication	REST API
Database	Neon PostgreSQL
Database ORM	SQLAlchemy
Hosting	AWS Lambda
Lambda adapter	Mangum
Backend testing	pytest
Version control	GitHub
CI/CD	GitHub Actions

---

**Grok Build**

I’ll profile the messy seed data so the proposal’s cleaning, dedupe, and review rules match the actual problems, then draft a Track 3 plan on your stack.

Plan mode is on so we can lock the product design before any code. I’ll profile duplicates, date ambiguity, and source conflicts next, then write the proposal.

The seed file is messy in specific, countable ways, so the proposal can lock cleaning rules instead of leaving them vague. I’ll write that up as the Track 3 plan on your stack.

---

**User**

i want it planned and built in a way such that it wont be hard to complete any optional req if i decide to later. also you are thinking narrowly. your proposal is  trying to build a system that will clean the exact css file given by the challenge. we need to be able to fix any types of predictable errors, not just ones made in the messy data example. so your suggestion to hardcode solutions for specific numerical values is a little silly.

---

**Grok Build**

You’re right: the last proposal treated the sample CSV as the spec. I’ll re-read the plan and recast it around general error types, configurable rules, and room to add the optional features later.

The sample file will be treated as a test fixture, not the rulebook. I’m rewriting the plan around general error types, data-driven rules, and hooks for the optional features.

The proposal now treats the challenge CSV as a fixture. TrueList is planned as a general cleaning system for predictable error types, with storage and interfaces that leave the optional extras addable later.

**What changed**

The old plan hardcoded sample cities, source spellings, and outlier numbers. That would fail the brief’s “unseen data” check. The new plan classifies problems by type: schema, coercion, missing, invalid, suspicious, and identity. A `$12` price is caught because it fails a money or outlier rule, not because the code contains `12`.

Rules live in a versioned rule pack: field types, bounds, outlier method, source precedence, alias maps. Default bounds are residential policy, not values copied from the sample file. Changing a threshold is a config change.

Matching and merge are also general. Identity comes from normalized address + state, not the messy `id`. Duplicate clusters store member rows and per-field candidates. Weak matches go to review instead of auto-merge.

**Optional extras, without a rewrite**

- Quality by source: snapshots stored per import and source; trends can be added later
- Side-by-side merge: cluster objects already hold candidates
- Readable rules: v1 exposes the active pack read-only; a later UI edits the same records
- Rollback: immutable raw rows, import batches, and audit events make restore possible later
- AI matching: another matcher strategy can write the same candidate records for human confirmation

v1 still ships the required floor: import, report, dedupe, review queue, export, tests, deploy, audit. The seed file is only used to demo and to prove the error types.

If this direction is right, say what to adjust, or approve the plan when you want implementation to start.

---

**User**

AI will be building most of this. I am worried about context windows. Please prepare an implementation plan that splits up the work into difference agent instances. please reccomend the quality of model needed for each task so that toekns aren't overspent. put this in the repo in a sensible place. 

---

**Grok Build**

I’ll split the build into separate agent packets with model-quality and context limits, then update the plan. The repo copy will wait until planning is confirmed, since this session is still in plan mode.

The build is now split into separate agent instances so no one chat has to hold the whole product. High-end models are reserved for the slices where a wrong assumption is expensive.

**Where it will live:** [`docs/implementation-plan.md`](docs/implementation-plan.md). Plan mode is still on, so that repo file is not written yet. Approve the plan and I will add it there.

**Agent split and model quality**

- Agent 0, contracts: **High**. Field catalog, rule pack, DB models, API types, pipeline interfaces.
- Agent 1, scaffold: **Low/fast**. Vite, FastAPI, pytest, empty CI. Mechanical work.
- Agent 2, coerce and validate: **High**. Error types and rule engine. This is the concept-grasp core.
- Agent 3, match, merge, audit: **High**. Identity and source precedence.
- Agent 4, API and persistence: **Medium**. Wiring, once contracts exist.
- Agent 5, frontend: **Medium**. Shell first, then real flows. Cleaning stays on the server.
- Agent 6, CI and deploy: **Medium**. Escalate only if deploy fails for a non-obvious reason.
- Agent 7, integration: **High**. Seam fixes only. No rewrite, no optional extras.
- Docs: **Low/medium**, with you editing the AI log and decision log.

**Context rules**

Each agent gets its packet, frozen contracts, owned files, and done checks. It does not get Track 1 or 2, the full messy CSV, or permission to reopen Agent 0’s contracts. After each slice, the next agent reads a short handoff, not the previous chat.

High models are only for Agents 0, 2, 3, and 7 unless a medium agent hits a real logic bug.

---

**User**

ok. your only actual task will be to create docs. a design doc that contains any design decisions from our plan. the implementation plan. then an agents.md where rules for the agents can be placed

---

**Grok Build**

I’ll treat this as a docs-only scope change: design decisions, the implementation plan, and agent rules. Plan mode is still on, so I’ll update the plan first and write the repo files after that scope is confirmed.

This pass is docs only. No app scaffold, no product code, no deploy.

When you approve execution, I will create these three files:

- [`docs/design.md`](docs/design.md): product, stack, pipeline, error types, rule engine, matching, data model, v1 scope, and how optional extras plug in later
- [`docs/implementation-plan.md`](docs/implementation-plan.md): agent split, model quality per slice, context packets, and done checks
- [`AGENTS.md`](AGENTS.md) at the repo root: standing rules later agents follow, including frozen contracts, no sample-value hardcoding, owned files only, and handoff requirements

`AGENTS.md` stays at the root so later coding agents pick it up automatically. The two longer docs go in `docs/`.

Approve the plan when you want those files written.

---

**User**

TrueList docs-only execution plan

Implement the plan as specified, it is attached for your reference. Do NOT edit the plan file itself.

To-do's from the plan have already been created. Do not create them again. Mark them as in_progress as you work, starting with the first one. Don't stop until you have completed all the to-dos.

---

**Grok Build**

I’ll write the three approved docs only: design decisions, the implementation plan, and agent rules. Starting with the design doc.

The three docs are in the repo. No app code was added.

- [`docs/design.md`](docs/design.md): product, stack, pipeline, error types, rule engine, matching, data model, v1 scope, and how optional extras plug in later
- [`docs/implementation-plan.md`](docs/implementation-plan.md): agent split, model quality per slice, context packets, and done checks
- [`AGENTS.md`](AGENTS.md): standing rules for later agents, including frozen contracts, owned files only, and no sample-value hardcoding

Later agents should start from `AGENTS.md`, then `docs/design.md`, then one packet from `docs/implementation-plan.md`.

---

**User**

i have questions regarding the agent flow. you say things such as "each agent will be given xxx" or a packet or a copntract or whatever. who/what is orchestrating this?

---

**Grok Build**

You are the orchestrator. Nothing in the repo currently starts agents, hands out packets, or advances the sequence on its own.

The implementation plan describes a **manual multi-chat workflow**. “Agent 0”, “packet”, and “contract” are roles and artifacts, not a running system.

**What each term actually is**

- **Agent instance:** a fresh Cursor chat, with a chosen model, working on one slice.
- **Packet:** the short brief you paste into that chat: goal, model tier, files to read, files it may edit, frozen decisions, out of scope, done checks, and the previous handoff.
- **Contract:** files Agent 0 writes, such as the field catalog, DB models, API schemas, and pipeline interfaces. Later agents read those files from the repo. They are not messages passed between agents.
- **Handoff:** a short note from the finished agent: files changed, commands run, tests, open issues. You save it and give it to the next chat.

**What you do between slices**

1. Open a new chat.
2. Pick the model tier for that agent.
3. Paste that agent’s packet from [`docs/implementation-plan.md`](docs/implementation-plan.md).
4. Let it work only on its owned files.
5. Check the done conditions yourself, or with a quick review.
6. Keep the handoff.
7. Start the next chat.

[`AGENTS.md`](AGENTS.md) is standing law the coding agent can pick up automatically. It does not schedule work. [`docs/design.md`](docs/design.md) is the product spec. It does not run the pipeline of agents.

The sequence diagram is a dependency order for you: Agent 1 waits on Agent 0, Agent 3 waits on Agent 2, and so on. Parallel work is optional, for example Agent 5a after scaffold while backend work continues.

If you want this automated later, that would be a separate orchestrator: a script or parent agent that opens each slice, checks tests, and starts the next one. That is not part of the current docs.

---

**User**

handoff is handlked how?

---

**Grok Build**

Handoff is also manual. The finished agent writes a short note. You keep it and give it to the next chat. Nothing copies it automatically.

**What the agent writes**

At the end of its slice, the agent should produce a handoff with:

- files changed
- commands run
- tests passed
- open issues

[`AGENTS.md`](AGENTS.md) requires that note before the slice counts as done. The next agent is supposed to start from that handoff plus its packet, without the previous chat.

**What you do**

1. Read the handoff.
2. Check the done conditions for that slice.
3. Save the note if you want the next agent to read it from disk.
4. Open a new chat and include that handoff in the packet.

**What the docs leave open**

The plan says a plain-text file is enough, and that new markdown docs need your approval. It does **not** name a required path, filename, or folder. It also does not say whether you paste the handoff into the next prompt or point the next agent at a file.

A practical pattern that fits the current docs:

- After Agent 2 finishes, save something like `handoffs/agent-2.txt`
- In the Agent 3 packet, add: `Previous handoff: handoffs/agent-2.txt`
- Tell Agent 3 to read that file, not the old chat

If the previous agent left open issues, you decide whether the next agent may fix them or whether you rerun the same slice.

So: the agent authors the handoff, you store and forward it, and the next agent consumes it. There is no orchestrator moving it between chats.

---

**User**

i would much rather just establich a progress log. 

---

**Grok Build**

A single progress log is a better fit than per-agent handoffs. I will not edit any markdown until you approve the wording.

**What it is for:** one running file that every agent reads first and updates when its slice is done. That replaces the “save a handoff and paste it into the next chat” step.

**Where:** [`docs/progress.md`](docs/progress.md)

**How it would work**

- You still start each agent chat and paste that agent’s packet.
- Each agent reads `docs/progress.md` plus its packet.
- When the slice is done, the agent appends one entry. It does not rewrite earlier entries.
- You check the new entry, then start the next chat.
- No separate handoff files.

**Proposed `docs/progress.md`**

```markdown
# Progress log

Agents read this file before starting a slice and append one entry when the slice is done. Do not rewrite earlier entries.

## Current state

- Last completed agent: none
- Next agent: Agent 0, freeze contracts
- Blockers: none

## Log

### YYYY-MM-DD — Agent N — short slice name

- Status: done | blocked
- Model tier:
- Files changed:
- Commands run:
- Tests:
- Open issues:
- Notes for the next agent:
```

**Docs that would also change, after you approve**

- [`docs/implementation-plan.md`](docs/implementation-plan.md): replace handoff language with “read and append `docs/progress.md`”
- [`AGENTS.md`](AGENTS.md): same replacement in the done rules

If this looks right, say to create the log and update those two files. I can also change the filename or entry format first.

---

**User**

approve

---

**Grok Build**

The progress log is in place, and the agent docs now use it instead of handoffs.

- [`docs/progress.md`](docs/progress.md): one running log. Agents read it first and append one entry when a slice is done.
- [`docs/implementation-plan.md`](docs/implementation-plan.md): packets now say to read and append the progress log.
- [`AGENTS.md`](AGENTS.md): agents may update the progress log; other markdown still needs your approval.

You still start each chat and check the new entry. The next agent reads `docs/progress.md`, not the previous conversation.

---

**User**

Describe the workflow including all requirements of the agents, and myself.

---

**Grok Build**

You run the workflow. Each coding agent is a fresh chat that does one slice, then writes the result into [`docs/progress.md`](docs/progress.md). Nothing starts the next agent automatically.

## Current state

Docs are in place. No application code exists yet. [`docs/progress.md`](docs/progress.md) says the next agent is Agent 0, freeze contracts. Do not start the 24-hour challenge clock until application implementation begins.

## Your workflow

1. Check [`docs/progress.md`](docs/progress.md) for the next agent and any blockers.
2. Open a **new** chat. Do not continue the previous agent’s chat into the next slice.
3. Choose the model tier named for that agent.
4. Paste that agent’s packet from [`docs/implementation-plan.md`](docs/implementation-plan.md). Include goal, model tier, files to read, files it may edit, frozen decisions, out of scope, done checks, and “read and append `docs/progress.md`”.
5. Let the agent work. If it starts summarizing the whole product, stop it and restate the packet.
6. When it finishes, read the new progress-log entry. Check the slice’s done conditions yourself.
7. If the slice is blocked or wrong, rerun that same agent or fix the blocker. Do not send a broken slice forward.
8. If the slice is done, start the next chat.

You also own work the agents should not finish alone:

- Create Neon and AWS credentials. Do not paste secret values into chat.
- Approve any new markdown besides progress-log appends.
- Ask explicitly if you want a commit.
- Write or heavily edit the AI log and decision log.
- Record challenge start and end times, hours worked, AI history, video walkthrough, and submission.
- Keep the challenge pack local. It is gitignored.

## Sequence you enforce

```mermaid
flowchart TD
  A0[Agent0_Contracts] --> A1[Agent1_Scaffold]
  A1 --> A2[Agent2_CoerceValidate]
  A1 --> A5a[Agent5a_FrontendShell]
  A2 --> A3[Agent3_MatchMerge]
  A3 --> A4[Agent4_ApiPersist]
  A4 --> A5b[Agent5b_FrontendFlows]
  A5a --> A5b
  A4 --> A6[Agent6_CiDeploy]
  A5b --> A7[Agent7_Integrate]
  A6 --> A7
```

- Agent 1 waits on Agent 0.
- Agent 2 waits on Agent 1.
- Agent 5a may start after Agent 1, using mocked API types.
- Agent 3 waits on Agent 2.
- Agent 4 waits on Agent 3.
- Agent 5b waits on Agent 4 and Agent 5a.
- Agent 6 waits on Agent 4.
- Agent 7 waits on Agent 5b and Agent 6.

## Requirements for every agent

From [`AGENTS.md`](AGENTS.md) and the implementation plan:

**Read first**

1. [`docs/design.md`](docs/design.md)
2. [`docs/progress.md`](docs/progress.md)
3. Its packet in [`docs/implementation-plan.md`](docs/implementation-plan.md)
4. Only the files named in that packet

**Do not receive**

- Track 1 or Track 2 briefs
- The full messy CSV, except Agent 7 may import it through the product
- Permission to redesign schema, rule actions, or API after Agent 0 freezes them
- Other agents’ unfinished files

**Scope**

- Implement only the assigned slice
- Edit only owned files
- Do not reopen frozen contracts unless the packet says so
- If a contract looks wrong, stop and report it
- Do not add optional extras as surprise features

**Data**

- Treat the seed CSV as a fixture, not the spec
- Do not hardcode sample prices, square footage, city typos, or row ids
- Classify problems as schema, coercion, missing, invalid, suspicious, or identity
- Follow cleaning, matching, and merge rules in the rule pack and design doc
- Do not commit `intern-build-challenge-main/`

**Safety**

- Do not paste, print, or commit secrets
- Use env var names only, never values
- Do not add or edit markdown without your approval, except appending to [`docs/progress.md`](docs/progress.md)
- Do not commit unless you explicitly ask

**Done**

- Slice tests pass
- Slice matches [`docs/design.md`](docs/design.md)
- Append one progress-log entry: status, model tier, files changed, commands run, tests, open issues, notes for the next agent
- Update Current state
- Do not rewrite earlier log entries
- Leave enough in the log that the next agent can start without this chat

**Token rules**

- One agent, one slice, one chat
- Prefer file paths over pasted file contents
- Keep the messy CSV on disk
- Use High only for Agents 0, 2, 3, and 7, unless a Medium agent is stuck on a real logic bug

## Requirements for each agent

**Agent 0, High.** Freeze field catalog, rule-pack schema, SQLAlchemy models, Pydantic API schemas, and pipeline interfaces. Read the design doc. Do not build UI, deploy, or invent features. Done when another agent could implement a stage from the contracts alone.

**Agent 1, Low/fast.** Scaffold Vite React/TS/Tailwind, FastAPI, pytest, `.env.example`, empty GitHub Actions workflow, and local run scripts. Do not implement cleaning rules or real screens. Done when frontend builds, backend imports, pytest collects, and health returns OK.

**Agent 2, High.** Implement coerce, validate, rule-pack loader, default rule pack, and unit tests. Generate test values. Do not hardcode sample outliers or load the full messy file. Do not do matching, UI, or deploy. Done when pytest covers coercion, date ambiguity, ZIP classes, missing vs invalid vs suspicious, and threshold changes via the rule pack.

**Agent 3, High.** Implement address normalization, matcher interface, v1 matcher, merge policy, cluster helpers, audit writer, and unit tests. Do not add HTTP routes, UI, or AI matching. Done when suffix/case variants cluster, colliding ids do not, consensus beats a single outlier, two valid disagreements open review, and every auto-change writes an audit event.

**Agent 4, Medium.** Implement FastAPI routes, Neon/Lambda DB sessions, staged import, review actions, export, quality snapshots, and API tests. Do not change merge rules or invent endpoints. Done when upload stages a file, bad headers leave canonical rows unchanged, review persists, export returns trusted CSV, and local persistence survives refresh.

**Agent 5, Medium.** Implement frontend screens and API client. Do not reimplement cleaning in the browser. Prefer SVG icons. Pass 5a: layout, routing, mocked report and queue. Pass 5b: real import, review, persist, export. Done when a user can import, read the report, resolve a review item, open history, export, and use the flow at phone width.

**Agent 6, Medium.** Implement GitHub Actions deploy, Lambda zip layout, Function URL notes, and env var names. Do not change product behavior to make deploy easier. Do not ask for secret values. Done when `main` can run tests, build the SPA, package FastAPI plus static files, and document the live URL check. Escalate to High only if deploy fails for a non-obvious reason.

**Agent 7, High.** Fix seams so the core flow works end to end. Read the progress log, requirement list, and the live or local app. May import the seed CSV through the product. Do not add optional extras, restyle the app, or change contracts unless a contract bug blocks the floor. Done when import, report, review, persist across refresh, export, mobile layout, and pytest all pass. Verify in the browser when tools are available.

**Docs and submission, Low/Medium plus you.** A Medium agent may draft the README from the challenge template and real commands. You own the AI log and decision log. New markdown still needs your approval.

## What “done” means for the challenge

The later build still has to hit:

- Deployed URL that works when clicked
- One core flow end to end
- Persistence across refresh and redeploy
- Usable mobile layout
- Tests for validation or dedupe rules
- Public or shared repo with a README a stranger can follow
- AI history and a one-page AI log
- One-page decision log
- 3 to 5 minute video walkthrough
- Messy file imported through the product
- Counts by problem type, before and after
- Explainable duplicate handling
- Persisted review queue with approve, reject, or edit
- Clean data export

---

**User**

why do i need to be pasting anything? if i'm pasting info from the docs then the agents can jsut as easily read it themselves

---

**Grok Build**

You do not need to paste the docs. That step was leftover from the earlier “packet” wording, and it is unnecessary.

The repo already has what an agent needs:

- [`AGENTS.md`](AGENTS.md) for standing rules
- [`docs/design.md`](docs/design.md) for product decisions
- [`docs/implementation-plan.md`](docs/implementation-plan.md) for that agent’s slice
- [`docs/progress.md`](docs/progress.md) for current state

An agent can read those files itself. Pasting the same text only burns tokens and creates a second copy that can drift from the files.

What you still have to do is **start the right chat**:

1. Open a new chat.
2. Pick the model tier for the next agent in the progress log.
3. Tell it which agent it is, for example: `You are Agent 0. Follow AGENTS.md.`
4. Check the progress log when it finishes.

That one-line assignment matters because the files describe every slice. Without it, the agent has to guess which slice is its job. After that, it can read the matching section of the implementation plan on its own.

The original concern was context size. The fix is a fresh chat plus “read only your slice,” not copy-paste.

---

**User**

I have decided to wait to do 5a until 5b can be done as well, they will be merged in agent5. i will explain this to agent 5. is this sufficient?

---

**Grok Build**

Explaining it to Agent 5 is enough for that one chat, as long as you wait until Agent 4 is done and you are explicit. It is not enough for the rest of the workflow, because the docs still describe two frontend passes.

**What already works**

Agent 5’s done check is already the full frontend: import, report, review, history, export, and phone width. Merging 5a and 5b does not change that outcome. It only skips the mocked shell.

**What you still need to tell Agent 5**

- You are Agent 5.
- Do the whole frontend in this chat.
- Use the real API from Agent 4. Do not build a mocked 5a shell first.
- Follow the Agent 5 done checks in [`docs/implementation-plan.md`](docs/implementation-plan.md).

Without that, Agent 5 will read the plan and the progress log, both of which still say 5a may start after scaffold against mocks.

**Why a chat note is not the whole fix**

These places still assume the split:

- [`docs/implementation-plan.md`](docs/implementation-plan.md): sequence diagram, “Pass 5a” / “Pass 5b”, and “Frontend shell may start after Agent 0 and Agent 1”
- [`docs/progress.md`](docs/progress.md): Agent 1 and Agent 2 notes still say Agent 5a may start

Agent 3, Agent 4, Agent 6, Agent 7, and AgentR will keep reading those files. A private instruction to Agent 5 does not update them.

**Timing**

Do not start Agent 5 now. [`docs/progress.md`](docs/progress.md) says the next agent is Agent 3. Merged Agent 5 should run after Agent 4, when the real API exists. Agent 6 can still follow Agent 4. Agent 7 still waits on both Agent 5 and Agent 6.

If you want this decision to stick without repeating it, the plan and future progress-log notes should say Agent 5 is one pass after Agent 4. I can draft that wording for your approval.

---

**User**

i can just change the plan. im only on agetn 3 right now. is this sufficent? then i can just say to agent 5, the same as the others

---

**Grok Build**

Yes. If you change the plan now, Agent 5 can be started the same way as the others: `You are Agent 5. Follow AGENTS.md.`

You are on Agent 3, so this is the right time. Agent 5 has not started, and the plan is what later agents will read.

Change the plan so it says:

- Agent 5 is one pass
- Agent 5 starts after Agent 4
- There is no 5a mock shell
- Agent 7 still waits on Agent 5 and Agent 6

Also update [`docs/progress.md`](docs/progress.md) Current state, or add a short note, so it no longer implies Agent 5a may start. Agent 1 and Agent 2 already wrote that in their log entries. Later agents are told to read the progress log, and those old notes will still mention 5a unless Current state overrides them.

Do not start Agent 5 until Agent 4 is done. After the plan change, the remaining order is Agent 3, Agent 4, Agent 5, then Agent 6 and Agent 7 as already sequenced.

---

**User**

Please do those tasks and then commit just your changes.

---

**Grok Build**

I’ll merge Agent 5 into one post-API pass in the plan, note that in the progress log, and commit only those doc edits. Other agents’ uncommitted work stays out of the commit.

Agent 5 is now one frontend pass after Agent 4. The plan change is committed as `f24b16d`.

[`docs/implementation-plan.md`](docs/implementation-plan.md) now says:
- Agent 5 starts after Agent 4
- Use the real API
- No mocked 5a shell
- Agent 7 still waits on Agent 5 and Agent 6

[`docs/progress.md`](docs/progress.md) Current state now says the same thing and that older Agent 5a notes are superseded. I left that file uncommitted because it also contains uncommitted Agent 1 and Agent 2 log entries. Other in-progress Agent 3 work was left uncommitted as well.

When you reach Agent 5, after Agent 4, you can start it the same way as the others: `You are Agent 5. Follow AGENTS.md.`

---

**User**

at what point do I need to have stuff ready that the agents cant control, such as setting up AWS and similar tools/services

---

**Grok Build**

You are about to start Agent 4. Local tools matter now. Cloud accounts become blocking later, mainly before Agent 6.

## Now, before or during Agent 4

Agent 4 owns API and persistence. It can write the code without AWS. It does need a database URL if you want real persistence instead of a fake local stand-in.

Have ready:

- Python and Node on this machine, which the earlier agents already used
- A local `.env` with `DATABASE_URL`, copied from [`.env.example`](.env.example)
- A Neon project, if you want Agent 4 to persist against the real stack

Create the Neon database yourself. Put the pooled connection string in `.env`. Do not paste that value into chat.

AWS is not required for Agent 4 or Agent 5.

## Before Agent 6

Agent 6 is the first slice that cannot finish without services you control. The plan says you create Neon and AWS credentials, and the agent must not ask for secret values.

Have ready before you start Agent 6:

- **Neon**: project, database, pooled `DATABASE_URL`
- **AWS**: account, Lambda, Function URL, and an IAM user or role that can deploy
- **GitHub**: remote repo, because CI/CD is GitHub Actions
- **GitHub Actions secrets**: at least `DATABASE_URL` and AWS deploy credentials, stored in the repo settings, not in git

Agent 6 can write the workflow and Lambda package before those exist. It cannot honestly finish “deploy and document the live URL” without them.

## Before Agent 7

Agent 7 verifies the live core flow. By then you need:

- A working deployed URL
- The live app able to import, persist, review, and export
- Browser access so the flow can be checked, including a phone-width layout

If Agent 6 could not deploy, Agent 7 will stall on the live checks.

## Before submission

These are yours, not the agents’:

- Public or shared GitHub repo
- Live URL
- 3 to 5 minute walkthrough on YouTube, Loom, or similar
- AI history from every tool you used
- AI log and decision log, written or heavily edited by you
- Start time, end time, and hours worked

## Practical order from here

1. **Agent 4:** local `.env` and Neon if you want real persistence now
2. **Agent 5:** no new accounts
3. **Before Agent 6:** AWS, GitHub remote, Actions secrets
4. **Agent 7:** live URL working
5. **Submission:** video, logs, repo visibility, times

If you want the least context-switching, create Neon during Agent 4 and create AWS plus GitHub secrets after Agent 5, before Agent 6.

---

**User**

I would prefer the agents themselves be able to request that I provide acces to whatever is needed if I havent set it up yet. adn they can document that I do so. agent 4 is currently working.

---

**Grok Build**

Agents can ask you for setup, and they can record that you did it. They still must not ask you to paste secret values into chat. Agent 4 is already running, so if you want it to follow this now, tell that chat after the docs are updated.

I will not edit the markdown until you approve the wording.

**What it is for:** let the current agent request missing access, wait for you to set it up locally, then document the request and your confirmation in the progress log.

**Proposed [`AGENTS.md`](AGENTS.md) addition**, under Safety:

```markdown
## Access and services

- If the slice needs a service, account, credential, or local tool that is not ready, ask the user to set it up.
- Ask for access, not secret values. Do not ask the user to paste connection strings, passwords, tokens, or keys into chat.
- Tell the user exactly what to create and where to put it, for example `.env` or GitHub Actions secrets.
- After the user confirms setup, continue the slice. Record the request and the confirmation in [docs/progress.md](docs/progress.md). Do not record secret values.
- If the user has not provided the needed access, mark the slice blocked and stop. Do not invent credentials or skip required persistence or deploy checks.
```

**Proposed [`docs/implementation-plan.md`](docs/implementation-plan.md) replacement** for the Agent 6 line “The human creates Neon and AWS credentials. The agent must not ask for secret values in chat.”:

```markdown
Any agent may ask the user to set up missing services or access. The agent asks for setup, not secret values. After the user confirms, the agent records the request and confirmation in [progress.md](progress.md). Agent 4 may request Neon and a local `DATABASE_URL`. Agent 6 may request Neon, AWS, a GitHub remote, and Actions secrets. Agent 7 may request a working live URL if deploy is not ready.
```

**Proposed [`docs/progress.md`](docs/progress.md) Current state addition:**

```markdown
- Access: agents may ask the user to set up missing services. They must not request secret values in chat. Record setup requests and confirmations in the slice log, without secrets.
```

If Agent 4 needs Neon before those docs land, you can tell that chat: `If DATABASE_URL or Neon is missing, ask me to set it up. Do not ask me to paste the connection string.`

Approve this wording if you want the three files updated.

---

**User**

approved

---

**Grok Build**

The access rule is now in the docs.

- [`AGENTS.md`](AGENTS.md): agents may ask you to set up missing services, must not ask for secret values, and must record the request and your confirmation in the progress log.
- [`docs/implementation-plan.md`](docs/implementation-plan.md): Agent 4 may request Neon and `DATABASE_URL`; Agent 6 may request Neon, AWS, GitHub, and Actions secrets; Agent 7 may request a live URL.
- [`docs/progress.md`](docs/progress.md): Current state now includes that access rule.

Agent 4 is already running and may have read the old rules. If it still needs Neon or `DATABASE_URL`, tell that chat: `If setup is missing, ask me to provide access. Do not ask me to paste secrets.`

---

**User**

commit waht we jsut did. only commit what you jsut touched as agetn 4 is still going on

---

**Grok Build**

Committed `bb21f29` with only the access-rule docs:

- [`AGENTS.md`](AGENTS.md)
- [`docs/implementation-plan.md`](docs/implementation-plan.md)
- [`docs/progress.md`](docs/progress.md)

Agent 4’s in-progress files are still uncommitted: `.gitignore`, `backend/app/main.py`, `backend/requirements.txt`, and the new API files.

