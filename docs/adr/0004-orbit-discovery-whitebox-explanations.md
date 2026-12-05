# White-Box Explanations and Outcome Taxonomy for Autonomous Orbit Discovery

This decision records the goal of distinguishing empty search results, authentication failures,
rate limits and network errors in cycle explanations. The current development
[DiscoveryOutcome](../../src/uuma/orbit_discovery.py) enum contains eight values: `SUCCESS`,
`WAITING`, `FAILED`, `NO_MATCH`, `TRANSIENT_FAILURE`, `AUTH_REQUIRED`, `BUDGET_REACHED`, and
`SKIPPED`. `DiscoveryResponse.resolve_outcome` reports `WAITING` for an in-progress response;
otherwise it uses the explicit outcome or derives success/no-match from artifacts. The
[planner](../../src/uuma/orbit_planner.py) constructs attempt and untried-path explanations;
the [Orbit service](../../src/uuma/question_orbit.py) persists supplied explanations and attempts
with cycle records and events. Check the actual configured providers and deployed version; an
explanation is not proof of a complete external search or scientific acceptance.

## Provider Protocol & Intra-cycle Fallback

`DiscoveryResponse` carries `outcome`, `error_detail`, and `duration_ms`. Providers self-classify operational status (e.g., missing credentials produce `AUTH_REQUIRED` rather than an empty result). When an attempt yields `NO_MATCH` or non-fatal failure, `OrbitRunner` performs intra-cycle sequential fallback, evaluating the next viable untried provider before concluding a cycle.

## State Transitions & Premature Pause Prevention

1. The current `complete_cycle` evaluates satisfaction, daily budget, provider quota and pending
   external requests before its no-source branch. A queued path is therefore not an unconditional
   guarantee that the Orbit remains active; explicit pause/stop and other controls also apply.
2. When no source was found, blocked paths with no untried path or deeper tier lead to `BLOCKED`.
   A separate no-source branch can set `PAUSED` after all open frontier items reach the configured
   attempt condition and no untried path or deeper tier remains. That code does **not** establish
   that every provider returned `NO_MATCH` for every question.
3. Pending external work can retain its request identity and wait without treating it as an empty
   result; see the [external-wait record](../operations/wisdom-external-wait-20261111.md).
4. Explanations surface attempts and remaining paths where the consuming interface supports them.
   Verify the actual current interface and receipt rather than assuming a deployment from this ADR.
