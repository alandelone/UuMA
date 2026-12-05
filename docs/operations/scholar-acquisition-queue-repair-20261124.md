# Scholar acquisition queue repair — 24 November 2026

> **Historical admission policy:** This record describes the November 24 deployment and its
> observed foreground-yield behavior. The later [automatic pipeline rule](../../rules/scholar-pipeline-execution.md)
> requires eligible work to progress and long tasks not to starve other stages. Current development
> source still has configuration-dependent legacy admission branches; the rule links the actual
> source. Check the selected release, worker configuration and real job claims rather than treating
> the queue counts, waiting samples or policy described below as current. Preserve applicable
> explicit pauses, source integrity checks and review holds.

The approved repair is implemented and deployed. The original DOI/PDF starvation and dependency-blocked screening/deep-reading suppression of profiles were corrected. Full three-profile canary acceptance remains partial: one selected profile and its original screening request succeeded; two still await legitimate foreground manual reading.

The user approved the [investigation proposal](scholar-acquisition-queue-investigation-proposal-20261124.md), then confirmed exclusive worker management by this session before the coordinated cutover.

## Observed results

At 20:53 SGT, all 36 original due PDF acquisition jobs had completed: **31 verified PDF results and 5 browser handoffs**. The latter are not completed downloads. The sampled handoff was picked up and became WAITING_HUMAN. Solar PDF acquisition totals reached 548 completed, from the originally reported 512, with no remaining READY acquisition job.

The first selected profile has a successful real `gemini-3.8-flash-medium` receipt; its original compatible SCREEN also succeeded. Exactly one screening job exists for that paper and collection. Two other selected profile samples remain RESOURCE_WAIT; final one-shot admission checks returned NOT_CLAIMED and made no model requests. Solar totals were 96 completed profiles and 218 completed screening jobs. These are live queue totals, not counts of new model requests attributed exclusively to this change.

Live verification after the final admission correction observed an active manual foreground task throughout the observation interval and **zero increase in profile attempt counts**. All six worker slots had fresh presence; skeleton-2 was executing the manual deep read, while the other slots were idle or waiting under normal admission/backoff rules.

## Runtime and changes

| Worker | Fixed runtime | Change |
| --- | --- | --- |
| network-1, network-2 | Acquisition queue v2 r2 | Shared PDF allocation, typed DOI backoff, safe DOI boundaries and browser bridge |
| model-1 | Acquisition queue v2 r3 | Dependency readiness, compatible screening reuse and profile foreground admission before claim |
| skeleton-1, skeleton-2 | Acquisition queue v2 r2 | Skip deep-reading claims without their parse dependency |
| parser-1 | Existing runtime unchanged | Not an affected release target |

All five affected slots use the opt-in policy v2. r3 changes only BUILD_PROFILE foreground admission; that queue belongs to model-1. Other roles retain their verified r2 snapshots. The worker launcher selects r3 on future starts. Each snapshot contains 338 verified source artifacts. Web and independent Catalog Reading manifest bytes remain unchanged. Catalog schema remains 21.

Claim selection and foreground preflight share dependency readiness. Missing-profile SCREEN and missing-parse SKELETON no longer appear as executable manual work. Expired RUNNING reservations retain normal fenced recovery; invalid explicit sources still reach authoritative review guards. Actual manual work keeps priority.

Network workers share committed allocation history: while eligible automatic PDF backlog exists, at most three automatic non-PDF allocations precede a PDF allocation. This bounds allocation, not remote completion time. Typed DOI outcomes distinguish not-found, rate limit and transient failures. Backoff begins at five minutes, doubles with bounded jitter, and honors longer Retry-After. Three new spaced all-provider not-found rounds produce recoverable review; lifetime counters are retained.

DOI reconstruction preserves balanced brackets and avoids joining subsequent prose, citations or identifiers. A corrected **42-candidate** recovery export was generated from inspected existing reference jobs, without identity updates or provider validation. It is a review artifact, not a complete catalog audit. The earlier export remains as superseded evidence.

Profile completion reuses a compatible existing SCREEN, including its future backoff or review hold. File/parse binding, source review and publication lease checks remain active. Final live inspection found that BUILD_PROFILE could still be claimed before yielding to real manual reading; r3 applies the existing foreground rule before claim, leaving night admission unchanged.

## Validation and safeguards

- The nine-file run had **78 passes and 7 failures**. All seven failures were independently reproduced with the backed-up original source in a separate package and an import-origin assertion. Two old pipeline fixtures lack the required paper profile; five tier expectations assume standard while existing configuration routes Antigravity. Assertions were preserved.
- Final DOI boundary/retry checks: **17 passed**. Final dispatch, reading-policy and foreground-admission checks after r3: **34 passed**, including repeated claims under an active valid manual deep read creating no profile attempts. These overlap the earlier run and must not be added together.
- Two concurrent fixture workers against 100 DOI and 36 PDF jobs passed allocation and duplicate-claim checks. Existing tests cover manual precedence, expired-lease fencing, future backoff, paused ownership, exact source guards and compatible screening continuation.
- Launcher fixtures accepted a valid release and rejected changed bytes, a wrong data owner and path traversal, without starting a service. New dispatch/retry modules passed Ruff.
- An isolated reverse-history query with 100,000 unrelated recent attempts needed no temporary sort. Eight runs measured median 7.15 ms, maximum 7.83 ms. Production write latency and general SQLite contention were not measured by this benchmark.

A consistent online catalog backup passed quick_check before the coordinated rollout. Every stop checked the exact process generation, idle presence and absence of a fresh owned lease. One attempted network drain timed out and left its active task intact; a later idle cutover succeeded. Existing acquisition daytime authorization was preserved. No database restore, bulk requeue, priority change, identity overwrite or held-task resume occurred.

Private evidence: `.uuma-local/queue-fix-20261124/`, including source backups, baseline failure replay, manifests, backup and drain receipts, real model/PDF canaries, `r3-live-acceptance.json` and `final-readback.json`.

## Remaining limits

The manual source-bound SKELETON recorded a model timeout on attempt one and was running attempt two on skeleton-2 at final readback. Successful layer receipts exist, but a completed PaperSkeleton is not yet established. This legitimate manual task can defer automatic profiles and parsing. Two selected profile samples have not completed downstream acceptance.

Existing source/identity review cases, old held browser visibility, independent Catalog Reading runner operation and general SQLite contention are separate issues. The DOI recovery candidates require validation and review. The repair does not establish that all historical backlog or model/provider failures are resolved.

If rollback is needed, stop only affected new admissions at a verified idle checkpoint and restore the saved preceding worker release/policy. Retain every new result, receipt, attempt and fence. Never restore the old database over new work.
