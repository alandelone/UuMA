# Repository Guidelines

## Role and startup

Contribute carefully to UuMA, the local-first control plane for Hermes agents. Start by reading this
file, `mission_status.json`, its current gate, and `active-session/HANDOFF.md`. Load `docs/`, `rules/`,
and `repomemory/` only when needed. Follow `rules/session-lifecycle.md`: start/resume the session,
wrap commands with `python -m uuma.session run --`, then generate handoff and pass `close` before
the final response. Missing or stale handoff blocks this managed session's completion.

`mission_status.json` is the only source of truth for stage, active skill, gate status, and blocker.
Stages move in one direction: discovery -> design -> execution -> verification -> complete. Only the
Orchestrator or user review boundary may approve a gate transition.

## Documentation and historical code

Start with [the documentation index](docs/README.md). Treat dated plans, review receipts,
archived code and CodeGraph results under `docs/reviews/` as historical evidence, not current
implementation. Resolve symbols against the owning repository current source and verify runtime
state against the running service. Default ripgrep searches exclude reviews via `.ignore`; use
`rg --no-ignore` with a specific review path when investigating historical evidence.
`.ignore` does not filter `git grep` or all IDE searches: scope them to the owning source or use
the explicit exclusions in [the documentation index](docs/README.md). Always check result paths.

## Project structure

- `src/uuma/` contains Python runtime code; `tests/` contains pytest contracts.
- `profiles/`, `integrations/`, `deploy/`, and `scripts/` contain agent and deployment tooling.
- `docs/` and `rules/` hold on-demand architecture, contracts, and mechanical constraints.
- `stage-gates/` owns pipeline contracts; `active-session/` owns current logs and handoff.
- `repomemory/` preserves decisions and findings; `test-fixtures/` holds fake inputs only.

## Build, test, and development commands

- `./init.sh`: create `.venv`, install dev dependencies, initialize isolated databases and fixtures
  under `.uuma-local/`; add `--serve` to start the API. On Windows, run it with Git Bash.
- `.venv/Scripts/python.exe -m pytest`: run all tests; append a test path for a focused suite.
- `.venv/Scripts/python.exe -m ruff check src tests`: lint with the 100-character limit.
- `.\scripts\start-uuma.ps1`: start the Windows HTTP control/audit endpoint.

## Style, tests, and changes

Use Python 3.11-3.13, four spaces, type hints, `snake_case` functions/modules, and `PascalCase`
classes. Name tests `test_<behavior>`. Knowledge-contract changes require focused provenance,
permission, event-chain, patch, and reversal tests. Use concise Conventional Commit subjects. Pull requests state scope, tests, schema impact, and evidence.

## Git delivery

Before handing off an implementation, stage every in-scope source, test,
documentation, and configuration change with `git add`, review the staged diff,
and commit it. Confirm there are no untracked or uncommitted in-scope files and
report the commit SHA. Use selective staging for mixed changes. Preserve unrelated
work and keep secrets, live data, private receipts, and generated artifacts out of Git.

## Scholar research content language

Use English for authored Scholar research content and project artifacts, including Field, Topic,
and Track names; descriptions and scopes; research questions and rationales; notes; and reports.
Conversation may follow the user's preferred language. The user clarified that this preference
does not request a change to the existing interface language. Preserve original source quotations
and immutable historical receipts, and retain translation history when updating existing records.
See `repomemory/scholar-language-policy.md` for the user decision and completed translation.

## Absolute prohibitions

- Keep control state in `uuma.db`, Wisdom-Oldman knowledge in `wisdom.db`, and never repurpose Hermes
  `state.db` or join these schemas.
- Keep knowledge record types distinct; preserve locations, conditions, and append-only history via
  supersession or compensating reversal.
- New claims remain candidates. Wisdom-Oldman may propose changes; only Orchestrator/user review may
  apply, reject, or reverse them.
- Keep Knowledge MCP operations semantic and backend-neutral; never expose raw vendor or SQLite APIs.
- Never weaken an assertion merely to make a failure pass. On repeated failure, follow
  `rules/testing-contracts.md`, update the missing context or execution contract, and restart from
  the current gate.
- Never destructively reset or clean a workspace without a verified committed baseline and explicit
  user authorization. Preserve and report unrelated user changes.

## Distributed Agent development and manual publishing

Before editing or deploying any specialist Agent, read
[the development and publishing runbook](docs/operations/agent-development-and-release.md).
It records source locations, production ownership, SSH access, Git baseline issues,
component impact, shared-gateway maintenance, receipts and rollback requirements.
The recorded server topology includes Brainstormer, Yonc, Honc, Wisdom, Forge and Librarian;
local definitions are development sources. Verify the actual running services and affected
profiles before changes. A Git commit does not deploy them. Publish manually only within the user's
requested scope. Never recreate migrated workstation databases or receivers.
Forge Z:/Hardware-Lab-Workspace and server /mnt/nas/Hardware-Lab-Workspace are the
same live workspace: coordinate a single writer before editing or using Git there.

## Scholar pipeline execution

Follow [the automatic pipeline rule](rules/scholar-pipeline-execution.md). Within
the authorized pipeline, tasks with no prerequisites or satisfied prerequisites
run and chain automatically. Paper-admission limits must not pause existing-paper
processing. Record real blockers, resume automatically when recoverable blockers
clear, and prevent long tasks from starving prerequisite-producing stages.
