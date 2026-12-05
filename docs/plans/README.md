# Plans and historical proposals

These documents preserve the decisions, proposals and evidence of specific work. Their status,
paths, test results and commands describe their recorded scope; a plan is not proof of current
implementation or deployment. Verify the owning source, later decisions, applicable rules and
running release. The [main index](../README.md) identifies component owners, and the
[release runbook](../operations/agent-development-and-release.md) governs specialist changes.

## Honc execution and life

The early design and implementation plans are [execution plan](honc-execution-agent-plan.zh-CN.md),
[detailed plan](honc-detailed-implementation-plan.zh-CN.md), and
[Hermes tool architecture](honc-agent-tool-architecture-2026-10-13.zh-CN.md). The
[habits discussion](honc-habits-body-tracker-discussion-2026-10-13.zh-CN.md) retains the user's
requirements and provenance.

The [life tool design](honc-life-tool-contracts-v1.zh-CN.md), [runtime draft](honc-life-runtime-manual-v1.zh-CN.md),
[backend foundation](honc-life-backend-foundation-v1.zh-CN.md),
[reminder policy](honc-reminder-policy-contract-v1.zh-CN.md), and
[original deployment record](honc-life-deployment-v1.zh-CN.md) describe successive 2026-10-13/14
milestones. Statements that tools do not exist or are not deployed apply to those milestones.
For current development definitions, see [life MCP](../../src/uuma/honc/mcp.py),
[life service](../../src/uuma/honc/life_service.py), and [Honc profile](../../profiles/honc/SOUL.md).
The [later Graph completion record](../honc-graph-completion.md) explains the explicit-user-report
path; inspect the deployed version and receipt before claiming a live operation succeeded.

## Other plans

- [Lab Bot implementation plan](labbot_implementation_plan.md): 2026-09-27 plan; the
  [commerce guide](../../extension/README.md) locates the separate extension checkout and UuMA host.
  Related historical 2026-09-27 records: [ecommerce browser workflow plan](../labbot_BROWSER_WORKFLOW_PLAN.md)
  and [Lab Bot MCP requirements v0.5](../labbot_MCP_REQUIREMENTS.md).
- [Question Orbit deployment plan](question-orbit-engine-wisdom-oldman-deployment.md): historical
  development and deployment decisions; consult the [Wisdom source](../../src/uuma/orbit_runner.py)
  and [current release guidance](../operations/agent-development-and-release.md).
- [Wisdom evidence reliability plan](wisdom-orbit-evidence-reliability.md): work plan and acceptance
  criteria; it does not by itself establish implementation or production completion.
- [Yonc Live Work review flow](yonc-live-work-review-flow.md): proposed and implemented scopes;
  use the [Live Work guide](../operations/live-work-loop.md) and current source for actual behavior.

Accepted product decisions within a historical plan can still apply. Check later user decisions
and specific governing rules instead of assuming that the entire document is either current or obsolete.
