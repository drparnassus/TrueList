# Agents rules update
_Exported on 12/22/2026 at 13:32:02 CST from Grok Build (3.35.11)_

---

**User**

I want you to adjust the agents md file. I want the following rules added, not word by word, but carefully integrated into the existing ruleset keepling in mind the full context of the project: - Implement only explicitly requested functionality.
- Prefer existing standard library and framework capabilities over custom abstractions.
- Do not introduce abstractions for hypothetical future requirements.
- Avoid unnecessary wrappers, adapters, helper functions and dependencies.
- Do not duplicate validation or business logic across components.
- Preserve meaningful error handling, type safety and test coverage.
- Prefer readability over minimizing line count....... END OF NEW RULES.......please propose the idea of what you are going to do, illaprrove it then you can start.

---

**Grok Build**

I'll read the current agent rules and project docs first, then propose how to fold the new rules in without rewriting the existing set.

The current `AGENTS.md` already covers slice scope, frozen contracts, and “no surprise features.” The new rules belong next to those, written for this multi-agent TrueList build rather than pasted as a generic list.

## Where they would go

I would keep the existing sections (`Read first`, `Scope`, `Data rules`, `Safety`, `Done means`) and add one **Implementation** section after `Scope`. Scope already answers *what* an agent may build. Implementation would answer *how* it should build it.

A few of the new rules overlap with lines already in `Scope`. I would fold those together so the file does not say the same thing twice.

## How each rule would land

**Implement only explicitly requested functionality**  
This matches “Implement only the assigned slice” and “Do not add surprise features.” I would tighten `Scope` so the packet, `docs/design.md`, and frozen contracts are the request. Anything else stays out, including extra endpoints, extra screens, and optional Track 3 extras beyond the extension points the design already names.

**Prefer standard library and framework capabilities**  
TrueList already chose FastAPI, Pydantic, SQLAlchemy, pytest, React, TypeScript, Vite, and Tailwind. Agents should use those, plus Python and TypeScript standard libraries, before writing custom parsers, validators, HTTP helpers, or state machinery.

**Do not introduce abstractions for hypothetical future requirements**  
This needs a carve-out. The design already requires some seams: rule packs as data, the matcher strategy interface, stored objects that later extras can read, and pipeline stages with stored inputs and outputs. Those are in the spec. New plugin layers, generic engines, or “so we can swap X later” wrappers are not.

**Avoid unnecessary wrappers, adapters, helpers, and dependencies**  
Same idea, applied to this stack: do not wrap FastAPI, Pydantic, SQLAlchemy, or React in extra layers unless the packet or a frozen contract requires it. Do not add a library when the chosen stack already covers the job.

**Do not duplicate validation or business logic**  
This is a real risk here. Cleaning, matching, and merge rules live in the rule pack and pipeline. The frontend must not re-clean data. The API must not re-implement coerce/validate/match/merge. A later agent should call the existing stage, not copy it.

**Preserve error handling, type safety, and test coverage**  
This fits `Done means` and the frozen contracts. Keep Pydantic/TypeScript types, keep meaningful failures (bad headers, parse errors, review vs reject), and keep the slice tests. Simplifying code is not a reason to drop those.

**Prefer readability over minimizing line count**  
This fits the handoff model: the next agent starts from files and the progress log, not this chat. Short, dense code that hides pipeline or merge behavior is worse than a few extra lines that a later agent can follow.

## What I would not change

- Read-first order, data rules, safety, and the progress-log done checklist
- Packet file ownership and “stop if a contract looks wrong”
- The design’s named extension points

## Proposed file shape

`Scope` would stay about slice boundaries, with the “only requested functionality” rule merged in. The new **Implementation** section would hold the stack, abstraction, duplication, error-handling, and readability rules. `Done means` would get a short reminder that tests, types, and error handling stay in place.

If this direction looks right, say so and I will edit `AGENTS.md` only. I will not touch other docs unless you ask.

---

**User**

approve

---

**Grok Build**

I'll update `AGENTS.md` as proposed: tighten Scope, add an Implementation section, and leave the other docs unchanged.

`AGENTS.md` now includes the new rules, folded into the existing sections.

**Scope** now says agents implement only the assigned slice and only the functionality that the packet, design, and frozen contracts request. Extra endpoints, screens, and product behavior stay out.

**Implementation** is a new section covering:
- Use the chosen stack and standard libraries first
- Keep the design’s named extension points; skip abstractions for hypothetical futures
- Avoid extra wrappers, helpers, and dependencies
- Keep cleaning, matching, and merge logic in the rule pack and pipeline
- Keep types, error handling, and tests
- Prefer readable code over shorter line counts

**Done means** now also requires that types, error handling, and slice tests stay in place.

Read-first, data rules, safety, and the progress-log checklist are unchanged. No other files were edited.

---

**User**

i also want an agent added. this one can be called agentR for review. its' job is to do a code review when asked. "Review the implementation for redundant logic, unnecessary abstractions, unused code, excessive dependencies and overengineering. Recommend simplifications without changing behavior, interface contracts or test coverage. Do not modify anything until approved." This is a good starting place as to what they should do. please suggestion what changes need to be made to any docs. 

---

**Grok Build**

I'll read the current agent rules and the docs that define agent packets, then propose where AgentR should be added and what each file would need.

AgentR should be an on-demand review role, separate from the Agent 0–7 build sequence. The current docs assume every agent implements a slice, owns files, and advances `progress.md`. Those assumptions need exceptions, or AgentR will try to code.

## Docs that should change

**`docs/implementation-plan.md`** is the main place. Agent packets live here, and later chats are started from this file.

Add an **Agent R: Review** packet after Agent 7, outside the mermaid sequence. Suggested packet:

- Model: High. The job is judgment: redundant logic, extra abstractions, unused code, extra dependencies, overengineering.
- When: only when you ask. It is not the next build agent after a slice.
- Goal: review the implementation for redundant logic, unnecessary abstractions, unused code, excessive dependencies, and overengineering. Recommend simplifications that keep behavior, interface contracts, and test coverage the same.
- Reads: `AGENTS.md`, `docs/design.md`, `docs/progress.md`, the frozen contracts, and the files in the review scope you name.
- Does not: add features, reopen contracts, restyle the UI, or change tests except to keep the same coverage after an approved simplification.
- First pass: report findings and recommended simplifications. Do not edit files.
- After you approve specific items: apply only those items, then run the existing tests for the touched slice.
- Done when: the review is written, and any approved edits still pass the same tests and keep the same contracts.

Also update these sections in the same file:

- **Context rules:** AgentR may read the files under review, including another agent’s finished slice. It still does not get Track 1/2 briefs or the full messy CSV.
- **Agent sequence:** leave the diagram as Agents 0–7. Add one sentence that AgentR is optional and on request, not a build step.
- **Packet template:** AgentR’s first pass has no edit list. “Edit only these files” applies only after you approve changes.
- **Token controls:** “One agent, one slice, one chat” still holds. A review chat is not a build chat. After AgentR, do not continue that chat into the next slice.
- **Model tiers:** add AgentR to the High list, next to Agents 0, 2, 3, and 7.

**`AGENTS.md`** needs a short AgentR exception. Several current rules would otherwise force it to implement:

- Read first, item 4: “Read only the files named in that packet.” For AgentR, the packet should name the review scope, and AgentR may read those implementation files.
- Scope: AgentR does not implement the assigned slice. It reviews.
- Implementation: those rules are the review checklist.
- Done means: a review-only pass does not append a build-slice entry or change “Next agent.”

A compact addition could be:

```markdown
## AgentR

AgentR runs only when asked. It reviews the named implementation against the Implementation rules above. It recommends simplifications that keep behavior, interface contracts, and test coverage. It does not modify files until those recommendations are approved. A review-only pass does not update Current state in docs/progress.md.
```

**`docs/progress.md`**: I would leave the log and Current state alone for now. Next agent is still Agent 1. AgentR is not a completed slice. If you later want a record of reviews, that can be a separate note that does not move “Next agent.”

## Docs that should stay as they are

**`docs/design.md`** is the product spec. AgentR is a process role, not product behavior. The design file already points to `AGENTS.md` and the implementation plan.

No new markdown file is needed. The packet belongs in the existing implementation plan.

## Decisions to confirm

1. **After approval, who edits?** The starting brief says “Do not modify anything until approved,” which can mean AgentR applies the approved simplifications, or that a later agent does. I recommend: AgentR applies only the items you approve, in the same chat, then runs the existing tests.
2. **Review scope:** you name the slice or files each time, for example “review Agent 2,” rather than AgentR scanning the whole repo by default.
3. **Progress log:** review-only stays out of Current state. If AgentR later applies approved edits, it appends one progress entry for that simplification pass.

If this matches what you want, say which of those three to lock in and I will draft the exact doc edits for approval before writing them.

---

**User**

1: AgentR implements 2: i would prefer the option to do either as TBD later 3: Add a seperate section for review agents (approve of everything else)

---

**Grok Build**

I’ll draft the exact wording for the three docs, including AgentR applying approved edits, a review scope you can set later, and a separate progress-log section. Then I’ll wait for your go-ahead before writing anything.

Here is the exact wording I would add. `docs/design.md` stays unchanged. `docs/progress.md` Current state stays on Agent 1. I will not write any of this until you approve the text.

## `AGENTS.md`

**Read first**, replace item 4 with:

```markdown
4. Read only the files named in that packet. AgentR may also read the files in the review scope named in the request.
```

**Safety**, replace the progress-log exception with:

```markdown
- The exception is [docs/progress.md](docs/progress.md): a build agent appends one Log entry when the slice is done and updates Current state. AgentR appends one Review agents entry and does not change Current state. Do not rewrite earlier entries.
```

**Done means**, add this line after the slice tests line:

```markdown
- AgentR follows the AgentR section below instead of the build-slice done checks.
```

**New section** after Implementation:

```markdown
## AgentR

AgentR runs only when asked. It reviews the implementation for redundant logic, unnecessary abstractions, unused code, excessive dependencies, and overengineering. It recommends simplifications that keep behavior, interface contracts, and test coverage. It does not modify files until those recommendations are approved. After approval, AgentR applies only the approved items and reruns the existing tests for the touched code. Review scope is named in the request: a slice, a file list, or the whole implementation. A review pass does not change Current state in [docs/progress.md](docs/progress.md).
```

## `docs/implementation-plan.md`

**Opening line**, add AgentR:

```markdown
This is the build plan for later agent instances. Product decisions live in [design.md](design.md). Standing rules live in [../AGENTS.md](../AGENTS.md). Slice status and review notes live in [progress.md](progress.md).
```

**Context rules**, after the “Give each agent only” list, add:

```markdown
AgentR is the exception: it may read the files in the review scope named in the request, including another agent's finished slice. That scope may be a slice, a file list, or the whole implementation.
```

**Context rules**, after the progress paragraph, add:

```markdown
AgentR records its work in the Review agents section of [progress.md](progress.md). It does not change Current state or Next agent.
```

**Model quality tiers**, High bullet, add AgentR:

```markdown
- **High:** strongest available reasoning model. Use for contracts, cleaning semantics, matching and merge, final integration, and AgentR reviews. Examples: Claude Opus thinking high or max, GPT high or extra-high, Grok 4.7 high or extra-high.
```

**Agent sequence**, after the existing paragraph under the diagram, add:

```markdown
AgentR is not in this sequence. Run it only when asked, against a named review scope.
```

**New packet** after Agent 7, before Docs and submission:

```markdown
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
```

**Packet template**, add:

```markdown
AgentR starts with the Agent R packet. Its first pass has no edit list. After approval, it may edit only the files needed for the approved simplifications.
```

**Token controls**, replace the High line with:

```markdown
- Use High for Agents 0, 2, 3, 7, and AgentR only, unless a Medium agent is stuck on a real logic bug.
- An AgentR review is its own chat. Do not continue a review chat into the next build slice.
```

## `docs/progress.md`

**Opening line**:

```markdown
Build agents read this file before starting a slice and append one Log entry when the slice is done. AgentR appends one Review agents entry when a review pass is done. Do not rewrite earlier entries.
```

**New section** after Current state, before Log:

```markdown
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
```

No sample AgentR entry would be added. The first real review would write the first entry.

If this wording looks right, say approve and I will apply it to those three files.

---

**User**

approve

---

**Grok Build**

I'll apply the approved wording to `AGENTS.md`, the implementation plan, and the progress log.

The AgentR done-check pointed “below,” but that section sits above Done means. I’ll correct that pointer.

AgentR is now documented in the three approved files. `docs/design.md` is unchanged, and Current state still points to Agent 1.

**`AGENTS.md`** has an AgentR section: review only when asked, recommend first, edit only after approval, then apply the approved items and rerun tests. Review scope can be a slice, a file list, or the whole implementation. Review passes do not change Current state.

**`docs/implementation-plan.md`** has the Agent R packet, High-tier assignment, and the note that AgentR sits outside the 0–7 sequence.

**`docs/progress.md`** has a separate **Review agents** section with an entry template. No review has been logged yet.

To start a review, name the scope, for example: “AgentR, review Agent 2” or “AgentR, review the whole implementation.”

