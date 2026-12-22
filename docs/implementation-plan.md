# TrueList implementation plan

This is the build plan for later agent instances. Product decisions live in [design.md](design.md). Standing rules live in [../AGENTS.md](../AGENTS.md). Slice status and review notes live in [progress.md](progress.md).

## Why the work is split

AI will write most of the code because one long-running agent will exhaust the context window and start contradicting earlier decisions. Split the work into fresh agent instances. Each instance gets a small packet, a frozen contract, and a hard file boundary.

Paste from this file. Do not paste the whole design doc plus the challenge pack into every agent.

## Context rules for every agent

Give each agent only:

- its packet from this plan
- [progress.md](progress.md)
- the frozen contract files it is allowed to read
- the files it owns
- the acceptance checks for that slice

AgentR is the exception: it may read the files in the review scope named in the request, including another agent's finished slice. That scope may be a slice, a file list, or the whole implementation.

Do not give any agent:

- Track 1 or Track 2 briefs
- the full messy CSV, unless the packet is integration and needs a fixture import through the product
- permission to redesign the schema, rule actions, or API once Agent 0 has frozen them
- other agents' unfinished files

If a later agent believes a contract is wrong, it stops and reports the conflict. It does not silently rewrite the contract.

Progress is recorded in [progress.md](progress.md). Each agent reads that file before starting. When the slice is done, the agent appends one entry and updates Current state. It does not rewrite earlier entries. The next agent reads the progress log plus its packet, not the previous chat.

AgentR records its work in the Review agents section of [progress.md](progress.md). It does not change Current state or Next agent.

You still start each chat, check the new log entry, and launch the next agent. 

## Model quality tiers

Use the cheapest tier that can do the slice correctly. Spend high-end tokens only where a wrong assumption is expensive.

- **High:** strongest available reasoning model. Use for contracts, cleaning semantics, matching and merge, final integration, and AgentR reviews. Examples: Claude Opus thinking high or max, GPT high or extra-high, Grok 4.7 high or extra-high.
- **Medium:** capable coding model, not max thinking. Use for API wiring, frontend flows, CI/CD, and tests that follow a written spec. Examples: Claude Sonnet medium or high, GPT medium or high, Grok 4.7 medium.
- **Low / fast:** cheap fast model. Use for scaffolding, boilerplate, config files, and mechanical refactors after contracts exist. Examples: Composer fast, Grok 4.7 low or fast, GPT low or fast.

Do not use High for Vite scaffolding, Tailwind spacing, or GitHub Actions YAML once the deploy packet is written. Do not use Low for merge policy or unseen-file validation.

## Agent sequence

```mermaid
flowchart TD
  A0[Agent0_Contracts_High] --> A1[Agent1_Scaffold_Low]
  A1 --> A2[Agent2_CoerceValidate_High]
  A2 --> A3[Agent3_MatchMerge_High]
  A3 --> A4[Agent4_ApiPersist_Medium]
  A4 --> A5[Agent5_Frontend_Medium]
  A4 --> A6[Agent6_CiDeploy_Medium]
  A5 --> A7[Agent7_Integrate_High]
  A6 --> A7
```

Agent 5 is one pass and starts after Agent 4, against the real API. Do not start a mocked frontend shell before that. Match and merge wait for coerce and validate output types. Integration is last and does not add features.

AgentR is not in this sequence. Run it only when asked, against a named review scope.

## Agent 0: Freeze contracts

- Model: High
- Why: every later agent inherits these decisions. A cheap model here creates rework everywhere.
- Owns: field catalog, rule-pack schema, SQLAlchemy models, Pydantic API schemas, pipeline stage interfaces
- Reads: [design.md](design.md) schema, error types, stored objects, and API list
- Does not: build UI, deploy, or invent product features
- Done when: another agent could implement a stage from the contracts alone, with no chat history

## Agent 1: Scaffold

- Model: Low / fast
- Why: mechanical repo setup. High models waste tokens here.
- Owns: `frontend/` Vite React TS Tailwind app, `backend/` FastAPI package, pytest config, `.env.example`, empty GitHub Actions workflow, local run scripts
- Reads: Agent 0 contracts and the stack list in [design.md](design.md)
- Does not: implement cleaning rules or real screens
- Done when: frontend builds, backend imports, pytest collects, health route returns OK

## Agent 2: Coerce and validate

- Model: High
- Why: this is the concept-grasp core. Format handling, missing vs invalid vs suspicious, and rule-pack interpretation are easy to get subtly wrong.
- Owns: `backend/app/pipeline/` coerce and validate modules, rule-pack loader, default rule pack, unit tests for error types
- Reads: field catalog, rule schema, error-type list, test rules from [design.md](design.md)
- Does not: matching, UI, or deploy
- Fixture rule: tests generate values. Do not hardcode sample outliers. A tiny CSV snippet is enough. Do not load the full messy file into context.
- Done when: pytest proves coercion, date ambiguity, ZIP classes, missing vs invalid vs suspicious, and threshold changes via rule pack

## Agent 3: Match, merge, audit

- Model: High
- Why: identity and source-precedence bugs are costly and hard to see in the UI.
- Owns: address normalization, matcher strategy interface, v1 matcher, merge policy, cluster persistence helpers, audit event writer, unit tests
- Reads: Agent 0 contracts, Agent 2 output types, matching and merge rules from [design.md](design.md)
- Does not: HTTP routes, UI, or AI matching
- Done when: suffix and case variants cluster, colliding ids do not, consensus beats a single outlier, two valid disagreements open review, every auto-change writes an audit event

## Agent 4: API and persistence

- Model: Medium
- Why: once contracts and pipeline functions exist, this is wiring plus import isolation. Medium is enough if the packet is strict.
- Owns: FastAPI routes, DB session handling for Neon and Lambda, staged import orchestration, review actions, export, quality snapshot writes, API tests
- Reads: API schemas, pipeline function signatures, stored objects
- Does not: change merge rules or invent endpoints
- Done when: upload stages a file, bad headers leave canonical rows unchanged, review actions persist, export returns trusted CSV, refresh-safe persistence works locally

## Agent 5: Frontend

- Model: Medium
- Why: product judgment and mobile layout matter, but the API contract removes most design risk.
- When: after Agent 4. Use the real API. Do not build a mocked shell first.
- Owns: `frontend/` screens and API client
- Reads: API schemas, screen list, core flow in [design.md](design.md)
- Does not: reimplement cleaning in the browser
- Done when: a user can import, read the report, resolve a review item, open history, export, and use the flow at phone width

Prefer SVG icons over emoji icons in the UI.

## Agent 6: CI and deploy

- Model: Medium
- Why: Lambda packaging, Mangum, and GitHub Actions need care, but the steps are known. Escalate to High only if deploy fails for a non-obvious reason.
- Owns: GitHub Actions deploy workflow, Lambda zip layout, Function URL notes, env var names
- Reads: stack, one-URL decision, local run commands
- Does not: change product behavior to make deploy easier
- Done when: `main` can run tests, build the SPA, package FastAPI plus static files, and document the signed live URL check for the private IAM Function URL

Any agent may ask the user to set up missing services or access. The agent asks for setup, not secret values. After the user confirms, the agent records the request and confirmation in [progress.md](progress.md). Agent 4 may request Neon and a local `DATABASE_URL`. Agent 6 may request Neon, AWS, a GitHub remote, and Actions secrets. Agent 7 may request a working live URL if deploy is not ready.

## Agent 7: Integration

- Model: High
- Why: this agent sees seams across frontend, API, pipeline, and deploy. It needs judgment, but it must not start a rewrite.
- Owns: bugfixes required to make the core flow work end to end
- Reads: [progress.md](progress.md), requirement coverage list, live or local app
- Allowed fixture: import the seed CSV through the product, not by pasting all rows into the prompt
- Does not: add optional extras, restyle the app, or change contracts unless a contract bug blocks the floor
- Done when: import, report, review, persist across refresh, export, mobile layout, and pytest all pass

Verify web UI in the browser when browser tools are available. Check the core flow, persistence after refresh, and a phone-width layout.

## Agent R: Review

- Model: High
- Why: finding redundant logic, extra abstractions, unused code, extra dependencies, and overengineering needs judgment. A cheap pass tends to miss behavior-preserving simplifications or to recommend unsafe cuts.
- When: only when asked. Not a build step, and not the next agent after a slice.
- Goal: review the implementation for redundant logic, unnecessary abstractions, unused code, excessive dependencies, and overengineering. Recommend simplifications without changing behavior, interface contracts, or test coverage.
- Review scope: named in the request. It may be a slice, a file list, or the whole implementation.
- Reads: [../AGENTS.md](../AGENTS.md), [design.md](design.md), [progress.md](progress.md), frozen contracts, and the files in the named review scope
- Does not: add features, reopen contracts, restyle the UI, or drop test coverage
- First pass: report findings and recommended simplifications. Do not edit files.
- After approval: AgentR applies only the approved items, then reruns the existing tests for the touched code.
- Done when: the review is written. If edits were approved, those edits keep the same behavior, contracts, and tests, and AgentR has appended one Review agents entry in [progress.md](progress.md).

## Docs and submission

- Model: Low or Medium, with human edit
- README can be drafted by a Medium model from the challenge template and actual commands.
- AI log and decision log should be written or heavily edited by the human. Those are scored as the candidate's judgment.
- New markdown in the repo still needs explicit user approval before it is added.
- Challenge submission also needs a public or shared repo, a clickable live URL, 3 to 5 minute walkthrough, AI history, start and end times, and hours worked. The private build may keep the repo private and the Function URL on `AWS_IAM` until an approved submission switch.

## Packet template

Each fresh agent starts with this, plus only its owned files:

- Goal
- Model tier
- Read these files
- Edit only these files
- Frozen decisions you must not reopen
- Out of scope
- Done checks
- Read and append [progress.md](progress.md)

AgentR starts with the Agent R packet. Its first pass has no edit list. After approval, it may edit only the files needed for the approved simplifications.

## Token controls

- One agent, one slice, one chat. Do not continue Agent 2's chat into Agent 5.
- Prefer file paths over pasted file contents when the tool can read the repo.
- Keep the messy CSV on disk. Agents read a few fixture rows or generate test data.
- If an agent starts summarizing the whole product, stop it and restate the packet.
- Use High for Agents 0, 2, 3, 7, and AgentR only, unless a Medium agent is stuck on a real logic bug.
- An AgentR review is its own chat. Do not continue a review chat into the next build slice.

## Challenge floor the later build must still hit

- Deployed URL that works when clicked
- One core user flow end to end
- Real persistence across refresh and redeploy
- Usable mobile layout
- Tests for validation or dedupe rules
- Public or shared repo with a README a stranger can follow
- AI interaction history and a one-page AI log
- One-page decision log
- 3 to 5 minute video walkthrough
- Messy file imported through the product
- Report of counts by problem type, before and after
- Explainable duplicate handling
- Persisted review queue with approve, reject, or edit
- Clean data export
