"""Verify the archived Scholar action snapshots without extracting or changing files."""

from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW = ROOT / "docs/reviews/scholar-rstv4-2026-09-30"
FORMAL = REVIEW / "formal-all11-current-integrated-2026-10-16"
ARCHIVE = REVIEW / "all11-current-integrated-2026-10-16.zip"
PATTERN = re.compile(r"evidence/scholar-all11-context-v2/action-\d+-all110\.json")


def main() -> None:
    manifest = json.loads((FORMAL / "manifest.json").read_text(encoding="utf-8"))
    entries = {name: data for name, data in manifest["files"].items() if PATTERN.fullmatch(name)}
    if not entries:
        raise ValueError("No action snapshots found in manifest")
    with zipfile.ZipFile(ARCHIVE) as archive:
        if json.loads(archive.read("manifest.json")) != manifest:
            raise ValueError("ZIP and external manifests differ")
        names = archive.namelist()
        archive_entries = [name for name in names if PATTERN.fullmatch(name)]
        if len(archive_entries) != len(set(archive_entries)) or set(archive_entries) != set(entries):
            raise ValueError("Snapshot member names differ or contain duplicates")
        for name, expected in entries.items():
            digest = hashlib.sha256()
            size = 0
            with archive.open(name) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
                    size += len(chunk)
            if size != expected["bytes"] or digest.hexdigest() != expected["sha256"]:
                raise ValueError(f"Snapshot failed manifest verification: {name}")
    extra = json.loads((FORMAL / "archived-extra-evidence.json").read_text(encoding="utf-8"))["files"]
    if not extra or any(manifest["files"].get(name) != value for name, value in extra.items()):
        raise ValueError("Additional archive inventory differs from the acceptance manifest")
    with zipfile.ZipFile(ARCHIVE) as archive:
        names = archive.namelist()
        for name, expected in extra.items():
            if names.count(name) != 1:
                raise ValueError(f"Missing or duplicated archive member: {name}")
            digest = hashlib.sha256()
            size = 0
            with archive.open(name) as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
                    size += len(chunk)
            if size != expected["bytes"] or digest.hexdigest() != expected["sha256"]:
                raise ValueError(f"Additional archive member failed verification: {name}")
    print(f"Verified {len(entries)} action snapshots and {len(extra)} additional members.")
    print("Other manifest members and scientific acceptance were not checked.")


if __name__ == "__main__":
    main()
