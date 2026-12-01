# Automatic Scholar pipeline execution

User decision recorded on 25 November 2026. This is the default execution rule
for the agreed Scholar/RSTV4 pipeline, including PDF acquisition, parsing,
Catalog research profiles, screening, initial reading, deep reading, assessment
and downstream stages within the user's authorized scope.

## Default behavior

A task with no prerequisites, or whose actual prerequisites are satisfied, must
be scheduled and executed automatically. Successful upstream work must make its
eligible downstream work runnable automatically. Do not require another Start,
Resume, per-paper click or approval merely to continue an already authorized
pipeline. Absence of a configured prerequisite means the task can proceed; it
does not mean the task should remain idle.

## Waiting and recovery

Wait only for an identifiable unmet prerequisite or actual blocking condition,
such as missing source data, failed source integrity, an applicable recorded
review hold, unavailable capacity, a retry deadline, a resource budget or an
explicit user pause. State the specific cause, affected stage and recovery
condition. Resource waits, retries and missing upstream artifacts must be
re-evaluated automatically and execution must resume when the condition clears.
Do not turn recoverable scheduling or infrastructure issues into manual reviews.

An unrelated task's wait must not stop otherwise eligible stages. Allocate stage
capacity so long deep reads and repeated retries cannot indefinitely starve
profiles, screening or other prerequisite-producing work. Priority must not be
mistaken for an unconditional collection-wide stop.

## Limits and research state

A paper-admission limit, such as 600 papers, limits new paper membership only.
It must not pause processing of papers already admitted at any pipeline stage.
Keep the limit unchanged while allowing existing work to finish. Genuine other
resource limits and explicit user pauses retain their defined scope.

Automatic execution produces candidate research outputs; it does not confer
scientific acceptance or permission to publish. Preserve source bindings,
identity, provenance and explicit research-review decisions. Do not use a
candidate's lack of scientific approval as an invented processing prerequisite.

## Verification and visibility

Report whether a stage is running, waiting on a named prerequisite/resource,
retrying, held for a recorded reason, or complete. Verify actual task claims and
outputs; process liveness or a READY row alone does not establish progress.
Treat unexplained idle eligible work as a pipeline defect to investigate and fix.
