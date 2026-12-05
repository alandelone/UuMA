# Scholar reading execution context

## Later canonical pipeline context

The QuickRead and Collection `auto_deep_read` fixture notes below preserve the execution
contract of earlier tests. Do not treat them as the current pipeline definition. In the later
RSTV4 Collection worker, successful parsing schedules a source-bound Research Profile, and
screening categories `DIRECT`, `METHOD_DATA`, and `RELEVANT` can schedule Skeleton work.
Manual deep requests remain a separate route. QuickRead retirement is activated per Catalog
database and historical jobs and records are retained. Check the active database and worker
release before asserting deployed behavior. See the [reading history update](../repomemory/scholar-catalog-reading-workflow.md),
the [RSTV4 worker](../../RSTV4/src/rstv4/acquisition_worker.py), and the
[automatic pipeline execution rule](scholar-pipeline-execution.md). Preserve the original
assertions and receipts of historical fixtures when maintaining those tests.

Batch model inputs with exactly the serializer used by model admission (currently
ensure_ascii=False, sort_keys=True, default spaced JSON). Compact Catalog identity
JSON and native content digests are separate namespaces; their shorter byte/char
length is not a valid model input estimate. Preserve the Skeleton-view long-case
failure and full-source assertions when correcting this execution context.

Located deep windows must budget the entire serialized request, including exact
source-span metadata, stable identities, output schema and all preceding layer
outputs. Raw character count alone is insufficient. Preserve all original text,
layer contracts, evidence and canonical-unit assertions. Use compact opaque
segment IDs only with collision checks and complete original parent/range
provenance; full source/receipt digests remain unchanged. Reject a true context
overflow as unfinished work, never silently truncate input or increase the
declared gateway budget. Retain located-deep-v2/v3 failures and the exact
four-layer payload diagnostic before continuing the narrow/full verification.
Duplicate source-span text and atom quotations may be represented by their exact
raw-source offsets/IDs only when deterministic expansion reproduces the complete
original input. Keep all scientific fields and dependencies, version the encoding
and prompts, and retain the dense pause fixture's original call-count assertions.

Migration checks use the declared current CATALOG_VERSION for the target version
and backup filename, while preserving every before/after row assertion and
verifying backup content. A schema increment is not a reason to remove backup
integrity checks. Preserve the original failed full-suite receipt.

FIFO fixtures requiring one job to precede another must explicitly assign
distinct queued timestamps. Windows can give consecutive inserts the same clock
tick; equal timestamps legitimately use the deterministic job-ID tie breaker.
Paper-ID iteration order alone does not establish dispatch order.

Historical night-policy fixture context: the tested release used a 00:00–08:00
Asia/Kuala_Lumpur automatic-reading window, with explicit manual requests taking
priority. Tests exercising that specific policy and release must supply the clock
required by their original fixture. Preserve dispatch timestamps, source digests,
publication leases, scope snapshots, output receipts and integrity assertions.
Policy-boundary tests exercise their own clocks; do not disable that release's
admission gate or weaken assertions merely to make a fixture pass. This historical
fixture requirement does not impose a night-only wait on the later authorized
pipeline: apply [the automatic pipeline rule](scholar-pipeline-execution.md), and
verify the selected release's actual policy separately.

For the historical foreign-source and `auto_deep_read` fixtures, preserve the
original explicit-intent, opt-in and recommendation assertions when testing that
contract; priority alone is not user consent. These fixture inputs do not define
the later Collection pipeline, whose profile and screening stages may automatically
schedule eligible Skeleton work as described above and in the pipeline rule.

Windows verification environments need the declared tzdata dependency for the
IANA zone. Preserve missing-dependency and missing-clock fixture failures and
their original source bytes, then rerun from the current verification gate. Do
not promote that gate or run real research jobs as part of fixture recovery.

Complete RSTV4 collection also needs its declared scientific-test extras (DSPy)
and core Pillow dependency. The lightweight UuMA/RSTV4 development interpreters
may omit these. Inspect interpreter/module availability first and use the existing
isolated `.uuma-local/scholar-collection-verification-v1/Scripts/python.exe` when
it contains the required dependencies. Bind tests to current RSTV4 source and
record source hashes. Preserve collection failures and skips; do not report them
as a passed full suite, remove tests, or upgrade the live service environment just
to supply test-only packages.


### Immutable Theme quotation transport

Theme evidence wire models must preserve source strings byte-for-string at the Unicode text level, including leading/trailing spaces and line endings; authored-label normalization must not trim quotation text. Verify an actual HTTP correction containing a trailing-space native atom with exact start/end, not only a direct Python call. Keep source/offset/atom assertions unchanged on transport failures.

### Actual pinned parser startup diagnostic

After a real dependency preflight and an unchanged independent check both time
out, retain both receipts and stop repeating the parser attempt. Measure each
pinned dependency-import step in a separate bounded subprocess, with timed stack
traces if needed. Keep magic-pdf1.2.2/transformers4.42.4 version assertions,
compatibility installation and the actual pdf_parse_main import. A diagnostic
observation window does not change the product timeout or prove PDF/parser-child
acceptance. Establish the slow dependency and durable execution context before
changing a runtime budget. Resume the same unparsed source job after recovery;
never recreate the request, alter the PDF identity or replay a successful parse.

The2026-10-25 pinned import diagnostic completed in81.609seconds with actual
pdf_parse_main available at80.547seconds. Its steps progressed through Paddle and
Torch imports; MinerU remained configured for cpu. The runtime startup contract is
a bounded120seconds, separate from per-stage PDF processing timeouts. Preserve
the exact pinned version/import checks, failure propagation and all source/quality
guards. Verify successful readiness, failed version/import and real timeout paths,
then current full regression and the same unparsed source job.

CPU policy must cover nested OCR constructors, not just the main MinerU model.
The installed1.2.2 RapidTable path explicitly requests CUDA in all three
RapidOCR-Paddle stages whenever hardware is visible, despite MinerU's cpu mode.
Preserve the reproduced GPU-allocation failure. In CPU mode force detection,
classification and recognition to CPU at that factory; retain explicitly selected
CUDA behavior and all pages/formulas/tables. An absent optional top-level OCR
package is distinct from a broken transitive dependency; never hide the latter.
Prove constructor wiring and actual complete-paper recovery without GPU predictor
configuration. An unrelated Torch backend flip is not justified by passing
two-page controls. Keep current full-suite source frozen while testing a candidate.


### MSIX materialization identity recovery, 2026-10-26

The full five-page default and disabled-MKLDNN controls both completed with the same model SHA; neither proves a backend defect. The unchanged bridge materialization then returned success with Markdown, content list and final manifest. Its private recovery auditor rejected lexical equality between a LOCALAPPDATA virtual path and the physical Codex MSIX LocalCache path. Retain that failed audit and successful files. A successor must prove filesystem identity with Path.samefile for the expected manifest/model, verify exact source/model/bridge digests and all original quality, child, history and foreign-key assertions, then reuse the completed materialization. Do not replay analysis/materialization, accept arbitrary same-content paths or weaken publication validation. This is an audit execution-context correction, not a product or scientific acceptance.


Candidate-mapping acceptance context, 2026-10-26: the first private auditor incorrectly assumed topics.field_id and stopped before creating proposals. Actual Topics are independent records and field_topics preserves the many-to-many association. Retain the failed auditor/copy; a separately labelled successor must select the existing target through that join, preserve all source and scientific-review guards, and leave both proposed mappings CANDIDATE. Do not alter the product schema to satisfy a verifier assumption.


Evidence archive context, 2026-10-26: the immutable pre-deep snapshot retains early initial attempts executed under earlier acceptance roots. The first archiver incorrectly assumed all delivery registries belonged to the latest library and stopped before copying or network calls. Resolve exact operation-hash filenames with a bounded rg search across this task's private evidence roots; require matching operation ID, run ID and identical original request digest for every discovered copy. Retain each original path and verified bytes. Do not invent a replacement registry, infer provider identity from a path, drop failed attempts or submit model inference. Remote receipt recovery uses GET only.


The archive successor also encountered the original freeze manifest's mixed Windows separator spelling (for example src/rstv4 plus a backslash filename). Normalize only relative path separators for lookup with Path.as_posix, reject conflicting normalized keys, retain the exact original manifest bytes and keep every per-file SHA comparison. Do not reinterpret this lookup failure as changed source or skip frozen-engine verification. Earlier failed archive helpers/empty destination directories remain retained; neither performed inference.


Windows fixed-release admission context, 2026-10-26: the first native fixture stopped because Get-FileHash is unavailable in this packaged PowerShell environment. Retain the failing scripts and fixture. Use the system SHA256 implementation through .NET streams for the launcher and independent byte-array hashing for fixture manifests; keep exact SHA256/source coverage/path/owner/schema/read-only checks. Do not install global modules, skip hashes, weaken refusal conditions or touch running production services to satisfy a test.


Fixed-runtime dependency context, 2026-10-26: the verified environment intentionally inherits system site packages. Enumerating every distribution finds both local and inherited metadata, so global uniqueness is not a valid lock contract. Preserve the first failed source-only preparation and its immutable source candidate. A successor must lock only the declared runtime/dev/build roots and their marker/extras-aware transitive closure, use Python's effective distribution lookup (never highest-version guessing), retain all candidate metadata origins, reject unmet parent constraints/editables, and require the clean isolated runtime's effective package versions to match. Do not install unrelated inherited packages, mutate the running production environment or claim preparation/activation before actual completion.


Fixed-release script editing context, 2026-10-26: a JavaScript replacement string containing a PowerShell regex dollar/quote sequence expanded replacement metacharacters, producing a syntax error. Native positive admission rejected it before any child or production action. Preserve that failed resolver; use literal-return replacement callbacks or exact patches, parse/re-run native tests, and keep every new binary/configuration/dependency assertion. No runtime guard is removed to make the script pass.
