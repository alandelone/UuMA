# Scholar acquisition queue investigation and proposed repair

> **Historical scheduling context:** Night-window statements and queue states in this record
> describe the policy and observations at the time. The later [automatic pipeline rule](../../rules/scholar-pipeline-execution.md)
> governs authorized work; retain applicable explicit pauses, review holds and actual prerequisites.
> Check the owning source and live service for implementation and current status.

Status: PROPOSED ONLY. Requested on 24 November 2026: investigate and propose before implementation.
Scope: (1) DOI retries starving PDF acquisition; (2) screening/deep-reading retries starving paper-profile generation.
Evidence window: 19:18-19:24 Asia/Singapore, 24 November 2026.
No product source change, Scholar database write, job claim, provider/model request, worker restart, review decision, collection resume or deployment was performed.

## Findings

| Finding | Verified evidence |
| --- | --- |
| PDF work is never selected | All 36 Solar LOCATE_PDF READY jobs have attempts=0, priority30. The first eight current NETWORK candidates are RESOLVE_PAPER, priority40. |
| Failed DOI work is repeatedly re-admitted | An observed DOI job for `10.1063/1` has 13,619 attempts. Three other examples have 4,224, 4,220 and 3,862 attempts. General exceptions become TEMPORARY_FAILURE and default to another attempt after30 seconds; fail_job has no attempt limit. |
| Some DOI inputs were truncated across whitespace | Preserved reference text contains `10.1063/1. 5140604`, while the queued DOI is `10.1063/1`. Other stored prefixes stop at `ijforecast.2018`, `ijforecast.2020` and `wene`, with continuations visible in the original reference. |
| An existing reconstruction helper is not used consistently | _record_reference and _record_library_reference call reference_repair.repair_doi_from_raw_text. release_deferred_references still extracts a whitespace-delimited DOI_PATTERN match. This proves a remaining vulnerable path, not the exact historical origin of every stored bad identifier. |
| Model queue rotation is overridden | claim_job rotates queue classes, then moves a queue containing a due user_requested task back to the front. It does not check whether SCREEN has a paper profile or SKELETON has its parse prerequisite. |
| The same blockage exists immediately before model execution | AcquisitionWorker._analyze makes every nonmanual job yield while foreground_reading_pending is true. Its legacy acquisition branch treats missing-dependency manual retries as foreground work. Changing claim order alone would leave this second guard blocking BUILD_PROFILE. |
| Waiting profile work has usable inputs | 63 READY BUILD_PROFILE jobs have attempts=0; another36 are RETRY_WAIT. The read-only candidate snapshot contains99 due profile jobs with database prerequisites. Three selected READY jobs passed the exact require_parse_source guard, file SHA-256 checks and extraction of23/25/25 prompt-input blocks. This is a sample, not validation of all99. |
| Current manual work is not dependency-ready | Of428 due legacy manual model candidates,425 lack a paper profile and3 lack a parse. None pass the database dependency check. The separate catalog_reading_jobs and catalog_source_jobs manual branches currently have no matching active reservation. |
| Allocation has an avoidable history-sort cost | Existing recent-priority lookup scans acquisition_attempts and uses a temporary ORDER BY B-tree inside BEGIN IMMEDIATE. Only its primary-key index exists. A read-only rowid-ordered reverse-history prototype removed that sort and found the last three network claims immediately in this sample. No claim is made that it fixes every SQLite lock issue. |

The preceding30-minute Solar completion window contained155 DOI retry outcomes,51 SCREEN resource waits and44 SKELETON resource waits, with no successful completion outcome. Counts and candidates are snapshots and change while background workers continue.

Primary source locations: RSTV4/src/rstv4/acquisition.py (claim_job, fail_job, complete_job, _enqueue, reference creation/release); acquisition_worker.py (_run_once, _handle_screen, _handle_build_profile, _handle_skeleton, _analyze); reading_policy.py (foreground_reading_pending); sources.py (resolve_doi, _get_json); reference_repair.py.

## Recommended design

### 1. Apply one dependency-readiness rule at both model admission gates

Introduce a shared, read-only dispatch decision for legacy acquisition jobs: dependency-ready, waiting for a known upstream dependency, held for review, in-flight reservation, or expired-lease recovery. These are scheduling decisions, not new persisted job statuses in the first version.

- SCREEN waits until the authoritative current screening context has a saved per-paper Research Profile. Missing profile is an upstream dependency, not a provider failure.
- SKELETON with an explicit parse_run_id waits for that source-bound parse; it must not silently switch to another parse. A request that legitimately permits latest-parse selection uses the existing same-paper lookup rule. Source integrity and identity-review generation remain authoritative execution checks.
- BUILD_PROFILE uses the exact payload file/parse pair and existing reuse contract. Source problems must remain visible through the existing review flow rather than being silently hidden in READY forever.
- Apply this decision before the manual-first queue probe and before normal candidate selection in claim_job. Apply the same legacy decision in foreground_reading_pending, which is also checked by _analyze. Updating only one location is insufficient.
- A due manual request with missing input retains its request, flags and history, but does not consume runnable slots merely by repeatedly discovering the same missing dependency. Once its dependency exists, its existing manual priority takes effect again.
- Preserve in-flight manual reservations, including the current expired-lease recovery contract. Expired RUNNING jobs must go through the existing fenced recovery path and dependency classification; they must not be permanently filtered out while still reserving foreground work.
- Leave the separate Catalog Reading/source manual branches unchanged in the initial patch. Preserve night-window admission, explicit deep-reading consent, budgets, quarantine, paused owners, frozen input checks and provider backoff. Do not set user_requested on automatic jobs to make them win.

Expected effect on this snapshot: after normal in-flight work reaches its checkpoint, the missing-input manual retries stop suppressing eligible profile generation at BOTH gates. The99 database-ready profile candidates become dispatch candidates under their existing authorization. Success still depends on each source guard and the actual model response.

### 2. Give automatic PDF work a bounded allocation opportunity

Retain executable manual requests first. Within automatic NETWORK work, distinguish PDF acquisition from identity/discovery work. If both have eligible backlog, allow at most THREE consecutive non-PDF claims before one eligible LOCATE_PDF claim. Priorities and age still order jobs within the selected family; an empty family never leaves a worker idle.

- Coordinate using committed acquisition-attempt order inside the existing claim transaction, so network-1 and network-2 share the same allowance. Do not use a separate per-process counter.
- Reuse existing append-only claim history, using insertion order rather than sorting the entire timestamp history. Validate reverse-history plans and large-history performance before accepting the implementation. No new scheduler service/table is proposed; if an index migration becomes necessary, disclose and review that separately.
- This is an allocation bound, not a promise that a PDF finishes downloading within four calls. Remote server latency and publisher intervention still apply.
- The bound applies to eligible automatic work when executable manual work is not continuously occupying the queue. Legitimate manual precedence is intentionally preserved.

The illustrative12-allocation shadow trace gives PDF slots4,8,12 while retaining DOI/discovery slots. This is a counterfactual policy trace, not execution of a changed scheduler or a production throughput result.

### 3. Classify DOI failures and stop rapid repetition

Keep metadata resolution separate from PDF downloading. Add structured provider-attempt outcomes at resolve_doi while retaining its existing human-readable error for compatibility. Do not classify provider failure by searching an opaque concatenated string.

Proposed policy values for review:

| Result | Proposed handling |
| --- | --- |
| HTTP429 | Honor Retry-After; do not retry earlier. Add a bounded delay if absent. |
| Timeout / HTTP5xx | Exponential backoff starting at5 minutes, then10,20,40,80,160, capped at6 hours, with bounded jitter. |
| No provider can resolve the DOI | Record all configured provider outcomes. Repeated consistent not-found results produce a recoverable DOI-review case after3 spaced validation rounds. A provider404 alone does not prove the DOI invalid or the paper unobtainable. |
| Visible whitespace/truncation evidence | Preserve raw reference text, create a reconstruction candidate and validate identity through the existing provider/metadata contract before replacing an identifier or linking papers. |

Retain all historical attempts; do not reset counters or infer three consecutive typed failures from the old lifetime attempt count alone. No automatic paper exclusion, merge or permanent invalid-DOI decision is proposed. An explicit retry must still honor rate limits.

### 4. Reuse and harden DOI reconstruction, then handle old records separately

Reuse reference_repair rather than building a parallel extractor. Audit its token boundaries and wire the same safe candidate extraction into deferred-reference release. Add negative cases so joining a wrapped DOI never absorbs following prose, the next reference or another identifier. Existing positive reconstruction tests alone are insufficient.

For already-stored prefixes, generate a provenance-linked candidate list showing original reference, old DOI, proposed DOI, provider outcome and affected jobs. Do not mass-overwrite paper identities or requeue every historical failure as part of a scheduler release. Existing paper/source identity decisions and append-only history require a separate reviewed recovery operation.

### 5. Make profile completion resume one compatible screening request

_handle_build_profile currently creates profile-bound SCREEN children for collection memberships; old manual SCREEN requests can already be waiting for the same paper. Their payload/rule-version-derived job IDs differ, so existing _enqueue uniqueness alone does not prove there will be a single model call.

Recommended handoff: when a compatible pending SCREEN request already exists for the same paper, collection and scope, let that request resume under its existing late-binding contract instead of emitting a duplicate child. Do not alter its input, manual flag or history. A frozen context that differs is not compatible and stays under the existing source/context review rules. Enqueue a new idempotent child only when no compatible request exists. This needs an explicit regression test before rollout.

## Alternatives considered

| Alternative | Assessment |
| --- | --- |
| Raise PDF/profile priorities or mark all jobs manual | Rejected: does not fix model preflight suppression, recreates starvation elsewhere and can widen authorization. |
| Add dedicated workers only | Insufficient: automatic profile execution can still be blocked by _analyze; bad DOI retries remain unbounded. A dedicated profile worker may be a later capacity choice after admission is correct. |
| New durable scheduler / job-state migration | Deferred: larger ownership, release and rollback impact than needed for these two faults. |
| Shared readiness + bounded family fairness + typed retry policy | Recommended. Fixes the observed selection rules and the second admission gate without bypassing review or resetting records. |

## Implementation boundaries and validation

Suggested modules: acquisition.py; acquisition_worker.py; reading_policy.py; sources.py; reference_repair.py; optionally one small shared dispatch-policy module. Reuse current service APIs and exact source guards. Initial target is no new business table or persisted job status. Preserve unrelated dirty working-tree changes.

Required isolated checks before any production change:

1. With100 repeatedly failing DOI jobs and36 due PDF jobs, two concurrent workers cannot exceed three consecutive automatic non-PDF claims while eligible PDF backlog remains. Verify leases, fencing and no duplicate claim.
2. Missing-profile SCREEN and missing-parse SKELETON stop accumulating attempts/model requests while waiting. A valid profile candidate can pass BOTH claim and pre-model foreground checks. Confirm this with queued data from the read-only snapshot in an isolated fixture.
3. An executable manual request still wins across queues; in-flight and expired-lease manual reservations retain recovery protection. Future-due, paused, quarantined and review-held work stays excluded. No change to night/deep-reading consent.
4. File hash, source-review epoch, exact paper/parse binding and frozen context mismatch still stop execution/publication through the original checks.
5. After a source-valid profile publishes, exactly one compatible screening continuation runs; original manual scope and immutable context/history remain intact.
6. Wrapped DOI examples reconstruct as candidates; complete DOIs and adjacent prose are not damaged. First-provider404, all-provider not-found, timeout,429 and5xx produce distinct policy outcomes.
7. Existing backoff is not shortened, old counters are retained and held cases are not bulk resumed. Add tests around the existing reading-policy and foreground-admission contracts, not weaker replacement assertions.
8. Query plans avoid a full history sort while holding the claim write lock; benchmark large unrelated history and concurrent heartbeat/lease traffic.

## Rollout proposal, after implementation approval

1. Implement behind one shared policy switch so claim and model preflight cannot accidentally run different admission semantics. Validate in isolated fixtures and replay candidate selection without network/model side effects.
2. Select a small source-verified canary:2 existing PDF-acquisition jobs and the3 inspected profile jobs. At the later authorized execution stage, observe actual downstream results and model receipts; a successful claim alone does not satisfy acceptance. Do not create fake replacement production jobs.
3. Publish only the affected acquisition worker release under current ownership/admission rules after active jobs reach safe checkpoints. This task did not restart or publish anything. Wider manual jobs remain protected, so the policy must be validated globally rather than just on one collection.
4. Observe15-30 minutes: PDF claims occur within the allocation bound, valid profile jobs are claimed, dependency-blocked retries fall, no duplicate model calls or source/review violations occur. Report model/provider failures separately from scheduler success.
5. On regression, stop new admissions at a safe checkpoint and restore the prior selected worker policy/release. Keep all results, receipts, fences and history; do not restore an old database over new work.

Plugin held-task visibility, the independent Catalog Reading runner and a general SQLite-contention redesign are separate issues. They are not claimed fixed by this proposal. A PDF browser request is created only if the existing lawful acquisition path actually reaches browser fallback.

## Evidence and limits

Private evidence directory: `.uuma-local/queue-proposal-20261124/` in UuMA. Files: observations.json, shadow-candidates.json, shadow-results.json, admission-evidence.json. The source hashes and Web/Reading manifest hashes were checked unchanged. Separate manual Reading/source reservations were checked, not assumed absent.

All eligibility replay and exact source/prompt-input checks were read-only. The shadow model readiness check uses database metadata and does not prove every candidate will pass a file/source-review check. Three exact checks passed; no model call, DOI-provider request, PDF acquisition, changed-policy worker execution or end-to-end completion was run. The proposal is reviewable; implementation and live throughput remain unverified.

## Subsequent approved implementation

The preceding evidence describes the investigation stage. After user approval, the worker repair was implemented and deployed. Real results, tests and remaining acceptance limits are recorded in the [implementation and runtime report](scholar-acquisition-queue-repair-20261124.md). Historical investigation observations above remain preserved.
