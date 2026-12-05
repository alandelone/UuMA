"""Audit common search boundaries for historical repository artifacts.

Run from any directory with Python and ripgrep installed. This is a read-only check;
it does not reindex CodeGraph or prove the behavior of every editor or search tool.
"""

from __future__ import annotations

import json
import sqlite3
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_DIRS = (
    "docs/reviews/",
    ".archify/",
    ".agents/teamwork/",
    "active-session/wisdom-code-audit/",
    "scratch/",
)
CODEGRAPH_EXCLUDED_DIRS = (
    "docs/reviews/",
    ".archify/",
    ".agents/teamwork/",
    "active-session/",
    "scratch/",
)
VSCODE_PATTERNS = (
    "docs/reviews/**",
    ".archify/**",
    ".agents/teamwork/**",
    "active-session/wisdom-code-audit/**",
    "active-session/.progress.md.*.tmp",
    "active-session/HANDOFF.md.bak*",
    "scratch/**",
)
GIT_EXCLUSIONS = tuple(f":(exclude){pattern}" for pattern in VSCODE_PATTERNS)


def historical(path: str) -> bool:
    path = path.replace("\\", "/").removeprefix("./")
    return (
        path.startswith(EXCLUDED_DIRS)
        or (path.startswith("active-session/.progress.md.") and path.endswith(".tmp"))
        or path.startswith("active-session/HANDOFF.md.bak")
    )


def run(*args: str) -> list[str]:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=False)
    if result.returncode not in (0, 1):
        raise RuntimeError(f"{args[0]} failed: {result.stderr.strip()}")
    return result.stdout.splitlines()


def main() -> int:
    failures: list[str] = []
    discovered = {p.replace("\\", "/").removeprefix("./") for p in run("rg", "--files", "--hidden")}
    leaked = sorted(p for p in discovered if historical(p))
    if leaked:
        failures.append(f"ripgrep discovered historical paths: {leaked[:5]}")
    for path in ("src/uuma/service.py", "active-session/HANDOFF.md", "active-session/progress.md"):
        if path not in discovered:
            failures.append(f"ripgrep did not discover current path: {path}")
    print(f"ripgrep: {len(discovered)} discovered files, {len(leaked)} excluded-path leaks")

    git_matches = run("git", "grep", "-l", "-F", "def ", "--", ".", *GIT_EXCLUSIONS)
    git_leaks = [p for p in git_matches if historical(p)]
    archived_matches = run("git", "grep", "-l", "-F", "def ", "--", "docs/reviews/")
    if not any(p.startswith("src/") for p in git_matches) or git_leaks or not archived_matches:
        failures.append(f"git grep source control or exclusions failed: {git_leaks[:5]}")
    print(
        f"git grep: {len(git_matches)} safe matches, {len(archived_matches)} archive controls, "
        f"{len(git_leaks)} excluded-path leaks"
    )

    settings = json.loads((ROOT / ".vscode/settings.json").read_text(encoding="utf-8"))
    missing = [p for p in VSCODE_PATTERNS if settings.get("search.exclude", {}).get(p) is not True]
    if missing:
        failures.append(f"VS Code search settings missing: {missing}")
    print("VS Code: exclusion settings checked; editor UI not exercised")

    index = ROOT / ".codegraph/codegraph.db"
    if index.is_file():
        uri = index.resolve().as_uri() + "?mode=ro"
        with sqlite3.connect(uri, uri=True, timeout=5) as conn:
            files = [row[0].replace("\\", "/").removeprefix("./") for row in conn.execute("SELECT path FROM files")]
            nodes = [row[0].replace("\\", "/").removeprefix("./") for row in conn.execute("SELECT file_path FROM nodes")]
        bad_files = [p for p in files if p.startswith(CODEGRAPH_EXCLUDED_DIRS)]
        bad_nodes = [p for p in nodes if p.startswith(CODEGRAPH_EXCLUDED_DIRS)]
        if bad_files or bad_nodes or not any(p.startswith("src/") for p in files):
            failures.append(f"CodeGraph index: {len(bad_files)} excluded files, {len(bad_nodes)} excluded nodes, or missing src")
        print(f"CodeGraph index: {len(files)} files, {len(bad_files)} excluded files, {len(bad_nodes)} excluded nodes")
    else:
        print("CodeGraph index: not present; index check skipped")

    for failure in failures:
        print(f"FAIL: {failure}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
