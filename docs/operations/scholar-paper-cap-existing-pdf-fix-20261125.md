# Paper cap and existing-paper pipeline recovery

## Full pipeline recovery (25 November 2026, 20:42 Singapore time)

This follow-up supersedes the earlier PDF-only scope below. The earlier fix was
incomplete: it retained the collection-wide PAUSED status and left four original
workers on the old paper-budget policy. The user explicitly requested restoration
of screening and deep reading as well as existing PDF acquisition.

The collection is now ACTIVE at revision 17. Its paper-admission limit and counted
membership remain 600; an additional paper is refused. The historical paper-budget
stop reason was cleared through the normal revision-checked resume lifecycle.
Storage, time, attempt, source, review, dependency and lease guards remain enforced.
There is no bulk status reset or scientific approval.

All six original acquisition workers now use the validated immutable r6 policy.
The four previously old slots were replaced at verified idle/no-lease checkpoints.
The existing two network workers and the separate active Catalog Reading worker
were preserved. Web collection controls use their own narrowly patched immutable
web-r3 snapshot; unrelated Web and SQLite fixes were retained.

Source recovery revalidated 247 legacy tasks held only for `Original parsed PDF
changed`: 125 research-profile jobs and 122 skeleton jobs. All passed current
membership, original PDF identity/hash and parse-generation checks. Of these,
211 retained explicit frozen parse bindings; 36 legacy skeleton tasks had no frozen
parse ID and were checked with their existing handler's latest-successful-parse
selection. The normal guarded retry operation restored these tasks without
rewriting inputs, source records or attempt history. Other stopped review tasks
were not reset.

Live inspection also showed that the general model worker had claimed deep work,
leaving no independent capacity for profiles and screening. Dedicated `profile-1`
and `screen-1` workers were therefore started from the same verified source and
current model environment, preserving active deep reads and router capacity limits.
The standard startup script now includes both roles. Its PowerShell syntax passed.
These workers process existing requests; they do not create new research scope.

The final audit verified eight unique workers with fresh presence, source and
environment checks. A profile job and three deep jobs were running; parsing and
PDF tasks also showed new activity, and 18 PDF-location jobs had completed since
resume at that snapshot. Screening had an independent worker ready to consume
eligible jobs; the 419 profile-dependent requests still await their corresponding
committed profiles. This is an automatic pipeline prerequisite, not a need for
manual release. Background parsing still respects the shared MinerU capacity.
Running work and restored admission do not imply completed or accepted research.

A 54-test worker regression selection passed. The seven cross-stage cap/resume
cases were then strengthened to use normal dispatch and passed independently on
both worker and Web candidates. Read-only Web package/owner admission passed.
The selections overlap and must not be summed. A fresh pinned-read online backup
passed quick_check; no database restore or schema change was performed.

The first live full-detail HTTP probe used an overly short three-second timeout
and stopped before retry/resume. The remaining operation resumed from its receipt,
without repeating worker replacements. The served root returned HTTP 200 and the
concise progress API subsequently confirmed ACTIVE, cap 600 and no global stop.
The separate Reading manifest and active execution were not restarted.

Current private receipts are in `.uuma-local/paper-cap-all-stages-20261125/`:
`publication.json`, `dedicated-workers.json`, `live-verification.json`,
`source-recheck.json`, `backup.json`, the two seven-case test logs and Web admission.
The earlier PDF-console receipts remain in the previous evidence directory.

## Earlier PDF-only recovery (25 November 2026, 18:43 Singapore time)

Verified on 25 November 2026 at 18:43 Singapore time. Both network workers now
run the fixed acquisition policy. The Chrome RSTV4 PDF console visibly showed
138 waiting tasks and a current existing-paper acquisition task. The paired
local bridge independently returned 138 waiting tasks. This confirms restored
visibility and task delivery; it does not mean those PDFs have been downloaded.

## Cause and behavior

The former paper-admission guard called the general budget pause operation at
600 papers. That changed the collection to PAUSED. Worker claims and browser
waiting-list queries required an ACTIVE owner, hiding pending PDFs belonging to
papers already admitted to the collection.

The fixed source refuses new paper admission at the configured cap without
globally pausing the collection. Capped discovery and new-seed jobs are skipped
without consuming attempts or starving existing PDF jobs.

For a historical pause whose recorded cause is specifically the paper budget,
the two network workers permit PDF acquisition only for existing members that
are neither excluded nor quarantined. Manual pauses and other budget causes
remain blocking. Storage, time, attempt budgets, source identity, lease fencing,
retry timing and human verification remain enforced.

The production collection remains PAUSED at revision 16 with its historical
paper-budget reason. This release restores existing PDF acquisition through
that specific reason; it does not broadly resume parsing, model work or deep
reading. No quota increase or bulk requeue was performed.

## Publication and live checks

- Selected immutable worker snapshot: `acquisition-paper-cap-20261125-r6`.
- Predecessor: `catalog-sqlite-concurrency-20261125-worker-integrated-081219176559`.
- Only network-1 and network-2 were stopped, each at a verified idle checkpoint
  with no live task lease. Actual child processes were 149520 and 132956 at audit.
- Both child environments matched the selected source, queue policy v2, NAS
  import/artifact roots and SQLite runtime settings. Fresh presence was recorded.
- The paper cap and counted memberships both remained 600. A read-only admission
  check refused an additional paper. Other resource budgets were clear.
- Web and Reading remained on their independently selected SQLite-integrated
  snapshots; their manifest bytes were unchanged by this publication.
- The browser console showed a current task for *Optimal Forecast Reconciliation
  for Hierarchical and Grouped Time Series Through Trace Minimization*, in
  WAITING_HUMAN. Its login or manual-download requirements remain for the user.

The first publication attempt rejected changed Web/Reading manifest baselines
before any pointer mutation or restart. Their newer selections were preserved
and the checked handoff was refreshed before the successful attempt.

## Validation and evidence

The development regression selection passed 72 tests. The final immutable
snapshot independently passed 62 tests, including the shared worker exception
identity and capacity-wait recovery tests. These selections overlap and must
not be added together. Three warnings remained: a Starlette test-client
deprecation and two expected runpy module-reexecution warnings in entry-point
fixtures. No schema change was made; catalog schema remains 21.

The release preserves the predecessor's SQLite and browser-import fixes. Its
additional shared exception module and worker imports prevent distinct
ResourceWait classes when the worker runs through `-m`. Unrelated development
parser correction overlays were not copied into this network-only release.

Private, ignored receipts are under `.uuma-local/paper-cap-fix-20261125/`:
`validation.json`, `release-tests.xml`, `publication.json`,
`live-verification.json`, both idle-drain receipts and
`surface-baseline-refresh.json`. No pairing credentials are included here.
The consistent online prepublication backup passed quick_check and is recorded
in `backup-receipt.json`. It was not restored over subsequent writes.

Rollback requires selecting the preserved predecessor manifest and draining
only the affected slots at idle checkpoints. Do not restore the older database
over new production writes. The predecessor reinstates the original paper-cap
visibility defect.
