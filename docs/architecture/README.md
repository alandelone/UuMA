# Architecture and design records

These documents combine architecture decisions, proposals and dated implementation observations.
They do not all describe one release. Start with the [main documentation index](../README.md),
the [MCP boundaries](../contracts/mcp-boundaries.md), the owning source and the
[release runbook](../operations/agent-development-and-release.md). Verify actual service state
and review later decisions before applying an older design or command.

## System and collaboration

- [System architecture](system-architecture.md), [Graph engineering](graph-engineering.md),
  [A2A contract](uuma-a2a-contract-v1.md), and
  [control-pipeline diagnosis](uuma-control-pipeline-diagnosis.md): baseline designs and dated
  diagnostics. UuMA control implementation starts in [service](../../src/uuma/service.py),
  [API](../../src/uuma/api.py), and [A2A node](../../src/uuma/a2a_node.py).
- [Agent research tools](agent-research-tools.md), [Wisdom critic](wisdom-research-critic.md),
  and [Brainstormer–Wisdom consultation](brainstormer-wisdom-consultation.md): research and
  collaboration decisions; validate the selected tools and release in their owning services.

## Agent and knowledge designs

- [Wisdom KAG](wisdom-kag.md) and [CPU server wiring](wisdom-cpu-server-wiring.zh-CN.md):
  knowledge architecture and historical candidate wiring. The
  [knowledge runtime rule](../../rules/knowledge-runtime.md) and current service configuration
  govern runtime checks.
- [Librarian architecture](librarian-architecture-v1.md) and
  [source coverage inventory](library-source-coverage-2026-10-28.md): accepted design and dated
  inventory. The [implementation history](../operations/librarian-implementation-status.md)
  records later deployments and publication receipts; check current coverage independently.
- [Brainstormer pilot](brainstormer-pilot-2026-10-21.zh-CN.md) and
  [navigation migration](brainstormer-navigation-server.md): migration-era work, not permission
  to rerun a database migration or replace the current owner.

## Migration and release history

- [Agent split audit](agent-split-audit-2026-10-21.zh-CN.md),
  [five-agent discussion](five-agent-server-discussion-2026-10-21.zh-CN.md), and
  [implementation status](distributed-implementation-status-2026-10-21.zh-CN.md) describe
  the 2026-10-21 migration stage, not the current fleet.
- [Account pool design](server-account-pool.zh-CN.md),
  [bounded-worker pilot](pool-worker-implementation.zh-CN.md), and
  [manual component release design](manual-component-release.zh-CN.md) are earlier records.
  See the later [pool runtime](../operations/provider-pool-runtime.md) and
  [guardian supervision](../operations/provider-pool-supervision-20261027.md) records.

Accepted decisions can remain relevant after a design ages. Check their exact scope and later
user decisions instead of treating a file's date alone as proof that its rules are obsolete.
