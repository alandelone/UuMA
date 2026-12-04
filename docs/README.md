# Documentation index

Use the current owning source for implementation, tests for verified contracts, and live service
configuration and receipts for deployed behavior. A document date is not proof of current behavior.

- [Repository instructions](../AGENTS.md) define the working rules.
- [Mission status](../mission_status.json) identifies the current gate and stage.
- [Session handoff](../active-session/HANDOFF.md) records recent work; verify live state.
- [Operations index](operations/README.md) distinguishes runbooks from dated receipts.
- [Agent development and release runbook](operations/agent-development-and-release.md) identifies
  owners, source locations and release checks. Verify the actual running versions before changes.
- [Project index](project-index.md) maps source areas to relevant architecture and contracts.
- [System architecture](architecture/system-architecture.md) is a historical V1 baseline; reconcile
  its implementation details with current code and deployment.
- [Research pipeline rule](../rules/scholar-pipeline-execution.md) governs authorized Scholar work.

## Historical material

[Reviews](reviews/) contain immutable evidence, archived source and dated test artifacts. They are
not a source of current implementation. Default ripgrep searches also exclude historical Archify
and teamwork artifacts, the Wisdom session audit and scratch scripts. Search a specific excluded
path with `rg --no-ignore PATTERN PATH`. The session handoff and progress remain searchable.
CodeGraph is configured through
`codegraph.json` to exclude reviews, historical Archify and teamwork artifacts, session material
and scratch scripts. Verify the index after changing exclusions and resolve symbols in the owning
current repository.
Dated plans, ADRs, the old project map, stage-gate reports and earlier handoffs preserve their
recorded context. A dated decision can still govern behavior: check its status, later decisions,
applicable rules and owning implementation rather than assuming it has expired.

RSTV4 and Yonc Graph have separate repositories. Source snapshots under reviews do not replace
their current checkouts or establish what is deployed.
