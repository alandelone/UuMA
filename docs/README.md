# Documentation index

Use the current owning source for implementation, tests for verified contracts, and live service
configuration and receipts for deployed behavior. A document date is not proof of current behavior.

- [Repository instructions](../AGENTS.md) define the working rules.
- [Mission status](../mission_status.json) identifies the current gate and stage.
- [Session handoff](../active-session/HANDOFF.md) records recent work; verify live state.
- [Agent development and release runbook](operations/agent-development-and-release.md) identifies
  owners, source locations and release checks. Verify the actual running versions before changes.
- [System architecture](architecture/system-architecture.md) explains boundaries; reconcile its
  implementation details with current code and deployment.
- [Research pipeline rule](../rules/scholar-pipeline-execution.md) governs authorized Scholar work.

## Historical material

[Reviews](reviews/) contain immutable evidence, archived source and dated test artifacts. They are
not a source of current implementation. Default ripgrep searches exclude them; search a specific
review explicitly with `rg --no-ignore PATTERN docs/reviews/...`. CodeGraph excludes reviews through `codegraph.json` when its index is rebuilt. An existing index
may still contain archived source until rebuilt: check the returned path and resolve the symbol again
in the owning current repository.
Dated plans, ADRs, the old project map, stage-gate reports and earlier handoffs preserve context.
Read them as time-stamped records, checking decisions and current state against their owner.

RSTV4 and Yonc Graph have separate repositories. Source snapshots under reviews do not replace
their current checkouts or establish what is deployed.
