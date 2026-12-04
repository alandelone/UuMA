# Standalone Read-Only Observatory Architecture

> **Implementation clarification, 2026-12-04:** The description below records the original
> design. The current [adapter connection helper](../../src/uuma/observatory/adapters/base.py)
> opens SQLite with `mode=ro` and a five-second timeout; it does not append `nolock=1`.
> Read-only mode does not itself mean lock-free reads. The [source verification rule](../../rules/observatory-readonly-sources.md)
> specifies the intended read-only behavior. Check each adapter and the deployed version when
> assessing transaction boundaries, remote ownership, and contention.

To guarantee that the All-in-One Observatory never modifies business databases, triggers control-plane migrations, or exposes privileged execution APIs, the Observatory runs as a standalone FastAPI service on port 8790 with a dedicated `observatory.db` read-only index cache. Rather than mounting within the existing UuMA control plane API (`uuma.api`), it operates in a separate process with strict read-only SQLite connections (`mode=ro&nolock=1`) and soft per-source degradation, ensuring that monitoring traffic cannot corrupt agent states or block orchestrator operations.
