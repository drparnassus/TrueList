# Agent rules

These rules apply to every coding agent working in this repo.

## Read first

1. Read [docs/design.md](docs/design.md).
2. Read [docs/progress.md](docs/progress.md).
3. Read the assigned packet in [docs/implementation-plan.md](docs/implementation-plan.md).
4. Read only the files named in that packet. AgentR may also read the files in the review scope named in the request.

Do not load Track 1 or Track 2 briefs. Do not paste the full messy CSV into context.

## Scope

- Implement only the assigned slice, and only the functionality that slice, [docs/design.md](docs/design.md), and the frozen contracts explicitly request.
- Edit only the files the packet owns.
- Do not reopen frozen contracts unless the packet says so.
- If a contract looks wrong, stop and report the conflict. Do not silently rewrite it.
- Keep optional Track 3 extras as extension points. Do not add surprise features, extra endpoints, extra screens, or extra product behavior.

## Implementation

- Prefer the chosen stack and the language standard libraries over custom machinery: FastAPI, Pydantic, SQLAlchemy, pytest, React, TypeScript, Vite, and Tailwind.
- Use the extension points already named in the design: rule packs as data, the matcher strategy interface, stored pipeline objects, and later extras that plug into those objects. Do not add new abstractions, plugin layers, or wrappers for hypothetical future requirements.
- Avoid unnecessary wrappers, adapters, helper functions, and dependencies. Do not wrap FastAPI, Pydantic, SQLAlchemy, or React unless the packet or a frozen contract requires it. Do not add a library when the chosen stack already covers the job.
- Do not duplicate validation or business logic. Cleaning, matching, and merge rules live in the rule pack and pipeline. The API and frontend call those stages; they do not reimplement them.
- Keep meaningful error handling, type safety, and test coverage. Do not drop Pydantic or TypeScript types, import or parse failures, or slice tests in order to simplify the code.
- Prefer readable code over a shorter line count. The next agent starts from the files and the progress log, not from this chat.

## AgentR

AgentR runs only when asked. It reviews the implementation for redundant logic, unnecessary abstractions, unused code, excessive dependencies, and overengineering. It recommends simplifications that keep behavior, interface contracts, and test coverage. It does not modify files until those recommendations are approved. After approval, AgentR applies only the approved items and reruns the existing tests for the touched code. Review scope is named in the request: a slice, a file list, or the whole implementation. A review pass does not change Current state in [docs/progress.md](docs/progress.md).

## Data rules

- The challenge seed CSV is a fixture, not the spec.
- Do not hardcode sample values such as a specific price, square footage, city typo, or row id.
- Classify problems by error type: schema, coercion, missing, invalid, suspicious, identity.
- Cleaning, matching, and merge rules live in the rule pack and [docs/design.md](docs/design.md).
- Challenge files under `intern-build-challenge-main/` are local reference only. Do not commit them.

## Safety

- Do not paste, print, or commit secrets. Do not read or touch .env.
- Use environment variable names in docs and examples, never values.
- Do not add or edit markdown docs without explicit user approval.
- The exception is [docs/progress.md](docs/progress.md): a build agent appends one Log entry when the slice is done and updates Current state. AgentR appends one Review agents entry and does not change Current state. Do not rewrite earlier entries.
- Do not commit unless the user explicitly asks.

## Access and services

- If the slice needs a service, account, credential, or local tool that is not ready, ask the user to set it up.
- Ask for access, not secret values. Do not ask the user to paste connection strings, passwords, tokens, or keys into chat.
- Tell the user exactly what to create and where to put it, for example `.env` or GitHub Actions secrets.
- After the user confirms setup, continue the slice. Record the request and the confirmation in [docs/progress.md](docs/progress.md). Do not record secret values.
- If the user has not provided the needed access, mark the slice blocked and stop. Do not invent credentials or skip required persistence or deploy checks.

## Done means

- Tests for the slice pass.
- AgentR follows the AgentR section above instead of the build-slice done checks.
- The slice matches [docs/design.md](docs/design.md).
- Types, error handling, and the slice tests remain in place.
- Append one entry to [docs/progress.md](docs/progress.md): status, model tier, files changed, commands run, tests, open issues, notes for the next agent.
- The next agent should be able to start from the progress log and its packet, without this chat.
