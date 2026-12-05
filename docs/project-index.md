# Project Index

> This map describes source areas, not a live deployment status. Start with the
> [documentation index](README.md) and verify paths and behavior against the owning source.

Use this page to locate context without loading the whole repository.

| Area | Purpose | Read when |
| --- | --- | --- |
| `src/uuma/service.py`, `event_store.py`, `projections.py` | Control-plane state and event projection | Changing task/run lifecycle |
| `src/uuma/knowledge_*.py`, `kag_*.py` | Wisdom knowledge lifecycle and rebuildable KAG projection | Changing evidence, claims, patches, or retrieval |
| `src/uuma/mcp_*.py` | Semantic MCP boundaries | Adding or changing agent-facing tools |
| `src/uuma/policy.py`, `router.py`, `auth.py` | Permissions and routing | Changing authority or agent selection |
| `profiles/`, `integrations/hermes/` | Agent policy and Hermes adapters | Deploying or changing profile behavior |
| `deploy/`, `scripts/` | Local services and deployment | Operating UuMA or Hermes |
| `tests/` | Executable contracts | Verifying any behavior change |

Architecture: [historical V1 system architecture](architecture/system-architecture.md).
[Multi-Agent logic graphs](logic-graphs.md) are also a historical V1 design, not the current
specialist roster or data-source map. Graph and KAG details:
`docs/architecture/graph-engineering.md` and `docs/architecture/wisdom-kag.md`. MCP contracts:
`docs/contracts/mcp-boundaries.md`.

Agent design conversations and specifications: [Agent Design Archive](agents/README.md).
The [Librarian design](agents/librarian.md) records the server-side memory
agent, Windows conversations/development/project files, and the expanded all-agent durable-data
scope. Verified domain locations and record families are in the
[Librarian source coverage inventory](architecture/library-source-coverage-2026-10-28.md).
The [complete architecture](architecture/librarian-architecture-v1.md) fixes daily midnight
capture and existing A2A/read-only MCP roles. The later [Librarian implementation status](operations/librarian-implementation-status.md) records
subsequent deployment and collection evidence. Verify current services and coverage before use.

Yonc Daily records form a chronological sequence (indexed in full under
[Yonc and Live Work](operations/README.md#yonc-and-live-work)), not parallel current
specifications: the [initial plan](yonc-daily-closed-loop-plan-2026-11-05.md),
[later parent-schedule fallback](yonc-parent-date-fallback-2026-11-11.md),
[earlier note control](yonc-daily-live-controls-2026-11-11.md),
[later title-tail control](yonc-daily-project-tree-2026-11-11.md), and
[Focus restoration release](yonc-daily-focus-tree-2026-11-11.md) record successive changes.
Verify the [Daily backend](../../yonc-graph/graph_app/daily.py),
[frontend](../../yonc-graph/graph_app/frontend/src/DailyView.tsx), and selected live release.

For the active mission, follow `mission_status.json`; then open only its named gate and the rules
linked by that gate.
