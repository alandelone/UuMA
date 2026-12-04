> **Documentation entry:** Start with [the documentation index](docs/README.md) for source ownership,
> historical records and verification steps. Check live deployment with its owning service.

# UuMA

## Architecture and source ownership

UuMA is a local-first control plane for Hermes agents. The Orchestrator coordinates specialist
agents and governed services. The current development sources are in `src/uuma/`, `profiles/`
and `integrations/`. Scholar's RSTV4 and Yonc Graph are separate repositories.

For specialist source locations and the established deployment model, consult the
[agent development and release runbook](docs/operations/agent-development-and-release.md).
Check the actual service configuration and release before changing or deploying anything.

## Development

Repository work uses the executable session journal described in
[`rules/session-lifecycle.md`](rules/session-lifecycle.md). Make this checkout importable using
the editable install below or that guide's `PYTHONPATH` setup. With the project Python, run
`python -m uuma.session start` (or `resume`), execute commands through
`python -m uuma.session run -- COMMAND ARGS`, then supply a structured `handoff` and run `close`.
The close gate rejects missing or stale handoffs and returns exit code 2. Command outcomes and
handoff versions persist in `.uuma-local/uuma.db`; `active-session/progress.md` is rendered from them.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
```

On Windows, the code default for `UUMA_DATA_DIR` is `%LOCALAPPDATA%\UuMA`.
This default does not identify the production owner. Check the running service configuration
and [release runbook](docs/operations/agent-development-and-release.md) before accessing data.

## Operations

The [agent development and release runbook](docs/operations/agent-development-and-release.md)
covers specialist ownership, manual publishing, service checks and rollback. The
[operations index](docs/operations/README.md) links component guides and explains how to use
dated incident and release records. Before executing a historical command, verify its target
against the current service configuration and authorized scope.

The [ChatGPT Web Bridge design](docs/agents/chatgpt-web-bridge.md) describes its consultation
boundary. Current capability permissions are defined in
[`chatgpt_bridge.py`](src/uuma/chatgpt_bridge.py). The
[observability record](docs/observability/hermes-performance.md) documents trace design.

## Design records

- [`docs/architecture/system-architecture.md`](docs/architecture/system-architecture.md)
- [`docs/architecture/graph-engineering.md`](docs/architecture/graph-engineering.md)
- [`docs/contracts/mcp-boundaries.md`](docs/contracts/mcp-boundaries.md)
- [`docs/observability/hermes-performance.md`](docs/observability/hermes-performance.md)
- [`docs/agents/`](docs/agents/)
