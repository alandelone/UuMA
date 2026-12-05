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

## Decision records, system maps, and observability

- [ADR 0001: Thick Chrome Extension Architecture](../adr/0001-thick-chrome-extension-architecture.md)
  and [ADR 0002: Independent MCP Worker Instance](../adr/0002-independent-mcp-worker-instance.md):
  2026-09-27 commerce extension records; see [the commerce source guide](../../extension/README.md)
  for the current checkout and direct `NativeHost` entry point.
- [ADR 0003: Standalone Read-Only Observatory](../adr/0003-standalone-read-only-observatory.md):
  Observatory separation and read-only boundary, clarified against the current adapter helper.
- [ADR 0004: Orbit Discovery White-Box Explanations](../adr/0004-orbit-discovery-whitebox-explanations.md):
  `DiscoveryOutcome` taxonomy and explanation transitions.
- [Project Map for Agents (2026-10-09 snapshot)](../PROJECT_MAP_FOR_AGENTS.md): historical
  CodeGraph-derived overview, not a live code index or deployment inventory.
- [All-in-One Observatory planning conversation (2026-10-14)](../observability/all-in-one-observatory-conversation-2026-10-14.zh-CN.md)
  and [Hermes observability and performance evaluation](../observability/hermes-performance.md):
  planning provenance and OTel/Phoenix trace contract.

Accepted decisions can remain relevant after a design ages. Check their exact scope and later
user decisions instead of treating a file's date alone as proof that its rules are obsolete.
