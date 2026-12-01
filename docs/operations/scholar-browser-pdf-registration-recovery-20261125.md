# Downloaded PDF registration recovery — 25 November 2026

The reported paper **Errors in PV power modelling due to the lack of spectral and angular details of solar irradiance inputs**, DOI `10.1016/j.solener.2019.12.042`, is registered and identity-verified. The original browser request is COMPLETED with its error cleared. At 2026-11-25 09:23 SGT, the downstream parse job is **RETRY_WAIT**, attempts **2**. Its recorded latest detail is `MinerU parser capacity is already in use`; a historical error detail alone does not describe the outcome of a currently running attempt.

## Root cause and repair

The original request's import target was on NAS. The earlier fixed-source worker deployment omitted explicit import/artifact owner settings, and AcquisitionService resolved its default relative to its installed code location. A fixed snapshot therefore used local import directories and rejected the older NAS assignment. This was a deployment regression in the queue rollout, not proof that the downloaded PDF was invalid.

The worker release now pins the original NAS import and artifact roots in its manifest, and the launcher passes those exact settings. Browser staging accepts only the configured import area or the existing data owner's local import area, under `browser/<exact request id>`. Wrong roots and sibling-request directories remain rejected. Local assignments created during the regression remain usable; no request targets were bulk rewritten.

The immutable r4 snapshot preserves the previously deployed r3 queue rules and overlays browser_bridge.py only. Both network slots switched at verified idle checkpoints; the network-1 drain also checked active bridge sockets. The parser v2 cutover is prepared and tested; a running parse is preserved if no safe idle checkpoint is observed. Do not claim the parser cutover completed without release-parser-1.json.

## Actual recovery evidence

- The downloaded file contains 13 pages, is 2,634,722 bytes, and contains the requested DOI. Its SHA-256 is `ebd28e0ea0982fccad713a7532a7a3f93e504c6bbad2752f80929a5173335d26`.
- Recovery used the production bridge's existing authenticated upload endpoint with the original request and execution identities. DOI, title and technical PDF checks returned VERIFIED. The canonical NAS copy has the same SHA-256; the original Downloads file and a private recovery backup were preserved.
- Exactly one source-bound PARSE_PDF continuation was created. Later attempts reached the parser and reported `MinerU parser capacity is already in use`. The independently running Catalog Reading parser uses the same bounded MinerU capacity; no active parsing process was terminated to free it.
- Chrome visual verification recovered after earlier automation timeouts. In the actual plugin popup, filtering by the exact DOI displayed no matching waiting task. A different paper was the active human-assisted task. The recovered paper is no longer displayed as a failed registration item.

## Validation and boundaries

All 11 browser bridge tests passed, including automatic-download and manual-upload compatibility across explicit owner configuration, exact request directory binding, unsafe path rejection and PDF identity checks. A separate focused parser test passed: legacy admission is blocked by missing-reading-dependency requests, while v2 can claim the same bound eligible parser job without altering those requests. Launcher fixtures passed valid owner propagation and rejected modified source bytes, a different data owner and path traversal. Initial parser fixture selected an older unrelated eligible job; binding its target and adding a legacy-denial/v2-admission comparison corrected the fixture without weakening its target assertion.

Fresh consistent online backups passed quick_check; no database restore occurred. Catalog schema remains21. Another workflow independently published `catalog-reading-run-now-20261125` and added user-authorized parser repair priority. Its current manifest and records were reconciled and preserved. Web was not changed by this repair. A temporary writer lock and stopped heartbeats were observed, then cleared without this task killing a database owner; the exact lock owner was not established and is not claimed fixed.

Registration is repaired; full parsing, profile extraction and screening are not implied complete by registration. No historical identity decisions, review holds, lifetime attempt counters or unrelated user priorities were reset. A model/provider timeout and a legitimate occupied parser are separate from the corrected import-path failure.

Private evidence: `.uuma-local/browser-import-fix-20261124/`, especially `recovery-receipt.json`, `owner-and-download.json`, `current-runtime-reconciliation.json`, `backup-receipt.json`, parser admission JUnit, launcher fixtures, drain/release receipts and `final-browser-recovery.json`. Older investigation snapshots remain preserved.
