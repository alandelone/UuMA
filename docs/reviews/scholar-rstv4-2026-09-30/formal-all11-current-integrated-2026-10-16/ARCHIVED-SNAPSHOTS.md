# Archived action snapshots

The 96 archived action snapshots are available in [the original acceptance ZIP](../all11-current-integrated-2026-10-16.zip) under `evidence/scholar-all11-context-v2/action-*-all110.json`. Each archived snapshot keeps its original member path, byte count, and SHA-256 from [the acceptance manifest](manifest.json).

The first cleanup removed 92 expanded duplicates. The remaining four (`0124`, `0127`, `0130`,
and `0246`) were later removed after their working-tree bytes were checked against their ZIP
members by SHA-256. Check the manifest for the exact member and verify its hash before use.

From the UuMA repository root, `.venv/Scripts/python.exe scripts/verify-archived-snapshots.py`
checks the ZIP and external manifests agree, then streams every matching snapshot to verify its
size and SHA-256. It does not extract files, check the other manifest members or prove scientific
acceptance. It exits with an error if a snapshot is missing, duplicated or inconsistent.

To inspect an archived snapshot, open the ZIP and use the path listed in the manifest. For a complete unpacked copy, extract the ZIP into a separate directory outside the active source checkout so its historical code cannot be confused with current source.

The manifest records paths relative to the extracted acceptance package. The 96 action files
are no longer present at those paths in the UuMA working tree. Tools that verify the manifest by
opening ordinary files must run against a complete extracted copy of the ZIP. The manifest inside
the ZIP and the manifest alongside this guide have the same recorded content. Other evidence in
the working tree continues to have its own original paths.

On 2026-12-04, all 1,387 manifest entries were checked against the ZIP for member path,
byte count and SHA-256. All matched. The working tree had exactly the 92 archived action
snapshots absent, and its other manifest entries matched. This is a point-in-time integrity
check; repeat it before relying on a later copy.

## Additional archived evidence

An additional 65 expanded evidence files (118,689,977 bytes) are retained as same-path members
of the original ZIP. Their exact paths, sizes and SHA-256 values are recorded in
[archived-extra-evidence.json](archived-extra-evidence.json) and the original acceptance manifest.
The verifier also streams and checks these members. Extract the original ZIP outside the active
checkout when an evidence consumer requires ordinary file paths. Other evidence with identified
references remains in place.
