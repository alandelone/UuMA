# Documentation index

Use the current owning source for implementation, tests for verified contracts, and live service
configuration and receipts for deployed behavior. A document date is not proof of current behavior.

- [Repository instructions](../AGENTS.md) define the working rules.
- [Mission status](../mission_status.json) identifies the current gate and stage.
- [Session handoff](../active-session/HANDOFF.md) records recent work; verify live state.
- [Operations index](operations/README.md) distinguishes runbooks from dated receipts.
- [Rules index](../rules/README.md) distinguishes repository rules from task-specific execution context.
- [Plans index](plans/README.md) maps historical proposals to current sources and rules.
- [Architecture index](architecture/README.md) maps design records to their owners and later evidence.
- [Agent development and release runbook](operations/agent-development-and-release.md) identifies
  owners, source locations and release checks. Verify the actual running versions before changes.
- [Project index](project-index.md) maps source areas to relevant architecture and contracts.
- [System architecture](architecture/system-architecture.md) is a historical V1 baseline; reconcile
  its implementation details with current code and deployment.
- [Research pipeline rule](../rules/scholar-pipeline-execution.md) governs authorized Scholar work.

## Component starting points

| Area | Implementation entry | Governing or operational context |
| --- | --- | --- |
| UuMA control | [ControlPlane](../src/uuma/service.py), [API](../src/uuma/api.py) | [MCP boundaries](contracts/mcp-boundaries.md), [release runbook](operations/agent-development-and-release.md) |
| Scholar | [RSTV4 acquisition worker](../../RSTV4/src/rstv4/acquisition_worker.py), [Catalog reading](../../RSTV4/src/rstv4/catalog_reading.py) | [Automatic pipeline rule](../rules/scholar-pipeline-execution.md), [historical reading transition](../repomemory/scholar-catalog-reading-workflow.md) |
| Yonc and Live Work | [Yonc Graph service](../../yonc-graph/graph_app/v2_service.py), [Yonc project MCP](../../yonc-graph/graph_app/mcp_project.py), [LiveWorkLoop](../src/uuma/live_work.py) | [Live Work guide](operations/live-work-loop.md), [assignment contract](yonc-action-assignments.md) |
| Honc | [Honc service](../src/uuma/honc/service.py), [life service](../src/uuma/honc/life_service.py) | [Honc integration rule](../rules/honc-native-integration.md), [release runbook](operations/agent-development-and-release.md) |
| Wisdom | [Knowledge service](../src/uuma/knowledge_service.py), [Orbit runner](../src/uuma/orbit_runner.py) | [Knowledge runtime rule](../rules/knowledge-runtime.md), [MCP boundaries](contracts/mcp-boundaries.md) |
| Librarian | [Scoped worker](../src/uuma/librarian_worker.py), [semantic reader](../src/uuma/librarian_read.py) | [Profile runtime](../profiles/librarian/runtime.md), [implementation history](operations/librarian-implementation-status.md) |
| Commerce extension | [Native host](../src/uuma/native_host/host.py), [extension checkout](../../labbot-commerce/) | [Checkout and storage guide](../extension/README.md) |
| Observatory | [Server](../src/uuma/observatory/server.py), [source adapters](../src/uuma/observatory/adapters/) | [Read-only source rule](../rules/observatory-readonly-sources.md), [architecture record](adr/0003-standalone-read-only-observatory.md) |

These links identify development checkouts, not deployed versions. RSTV4 and Yonc Graph can have
independent branches and uncommitted changes. Check their working trees and the actual running
release before making a change or relying on a behavior.
Yonc's `yonc-project` tool definitions live in the separate Yonc Graph checkout, while UuMA's
`uuma-worker` provides other Yonc-specific operations. A search limited to UuMA cannot establish
that a `yonc-project` tool is absent. Check the MCP facade, its API and the selected runtime together.

## Historical material

[Reviews](reviews/) contain immutable evidence, archived source and dated test artifacts. They are
not a source of current implementation. Default ripgrep searches also exclude historical Archify
and teamwork artifacts, the Wisdom session audit, old handoff backups, temporary progress
projections and scratch scripts. Search a specific excluded path with `rg --no-ignore PATTERN PATH`.
The current session handoff and progress remain searchable; backups and temporary projections are
historical copies, not additional current handoffs.
The [Scholar acceptance snapshot guide](reviews/scholar-rstv4-2026-09-30/formal-all11-current-integrated-2026-10-16/ARCHIVED-SNAPSHOTS.md)
locates 96 expanded duplicates retained in their original ZIP and explains how to verify them.
The exclusions apply to ripgrep's normal discovery, not every search tool: `git grep` searches
tracked historical files even when `.ignore` excludes them, and `rg --no-ignore` or an explicit
historical path can include them. For `git grep`, scope the search to the current owning source,
for example `git grep -n PATTERN -- src/ tests/`, or explicitly exclude the historical paths:

```text
git grep -n PATTERN -- . ':(exclude)docs/reviews/**' ':(exclude).archify/**' ':(exclude).agents/teamwork/**' ':(exclude)active-session/wisdom-code-audit/**' ':(exclude)active-session/.progress.md.*.tmp' ':(exclude)active-session/HANDOFF.md.bak*' ':(exclude)scratch/**'
```

In PowerShell the single quotes preserve the Git pathspecs. The checked-in
[VS Code workspace settings](../.vscode/settings.json) exclude the same historical areas from its
default search; they do not delete or hide the files from the Explorer. Search exclusions can be
overridden or disabled. Other editors and tools have their own settings: confirm returned paths and
configure them separately. To find RSTV4 or
Yonc Graph implementation, search the corresponding checkout instead of the archived copies here.
CodeGraph is configured through
`codegraph.json` to exclude reviews, historical Archify and teamwork artifacts, session material
and scratch scripts. Verify the index after changing exclusions and resolve symbols in the owning
current repository. Run `python scripts/check-document-search.py` to audit ripgrep discovery, the
documented Git exclusions, VS Code settings and any local CodeGraph index. The check does not
exercise an editor UI or configure other search tools.
Dated plans, ADRs, the old project map, stage-gate reports and earlier handoffs preserve their
recorded context. A dated decision can still govern behavior: check its status, later decisions,
applicable rules and owning implementation rather than assuming it has expired.

RSTV4 and Yonc Graph have separate repositories. Source snapshots under reviews do not replace
their current checkouts or establish what is deployed.
