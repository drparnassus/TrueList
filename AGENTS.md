# Agent rules

These rules apply to every coding agent working in this repo.

## Read first

1. Read [docs/design.md](docs/design.md).
2. Read [docs/progress.md](docs/progress.md).
3. Read the assigned packet in [docs/implementation-plan.md](docs/implementation-plan.md).
4. Read only the files named in that packet.

Do not load Track 1 or Track 2 briefs. Do not paste the full messy CSV into context.

## Scope

- Implement only the assigned slice.
- Edit only the files the packet owns.
- Do not reopen frozen contracts unless the packet says so.
- If a contract looks wrong, stop and report the conflict. Do not silently rewrite it.
- Keep optional Track 3 extras as extension points. Do not add surprise features.

## Data rules

- The challenge seed CSV is a fixture, not the spec.
- Do not hardcode sample values such as a specific price, square footage, city typo, or row id.
- Classify problems by error type: schema, coercion, missing, invalid, suspicious, identity.
- Cleaning, matching, and merge rules live in the rule pack and [docs/design.md](docs/design.md).
- Challenge files under `intern-build-challenge-main/` are local reference only. Do not commit them.

## Safety

- Do not paste, print, or commit secrets.
- Use environment variable names in docs and examples, never values.
- Do not add or edit markdown docs without explicit user approval.
- The exception is [docs/progress.md](docs/progress.md): append one entry when the slice is done, and update Current state. Do not rewrite earlier entries.
- Do not commit unless the user explicitly asks.

## Done means

- Tests for the slice pass.
- The slice matches [docs/design.md](docs/design.md).
- Append one entry to [docs/progress.md](docs/progress.md): status, model tier, files changed, commands run, tests, open issues, notes for the next agent.
- The next agent should be able to start from the progress log and its packet, without this chat.
