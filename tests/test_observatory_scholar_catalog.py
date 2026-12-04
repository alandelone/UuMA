import sqlite3
from contextlib import closing
from datetime import UTC, datetime

import pytest

from uuma.observatory.adapters.scholar_catalog import _job_bucket, _resolved_profile_failure


@pytest.mark.parametrize(
    ("status", "parent", "identity", "scheduled_at", "expected"),
    [
        ("READY", "ACTIVE", "VERIFIED", "past", "queued"),
        ("READY", "ACTIVE", "VERIFIED", "future", "retry_wait"),
        ("RUNNING", "ACTIVE", "VERIFIED", "future", "running"),
        ("RUNNING", "ACTIVE", "VERIFIED", "past", "recovery_pending"),
        ("RESOURCE_WAIT", "ACTIVE", "VERIFIED", "past", "resource_wait"),
        ("RETRY_WAIT", "ACTIVE", "VERIFIED", "past", "retry_wait"),
        ("WAITING_DEPENDENCY", "ACTIVE", "VERIFIED", "past", "waiting_dependency"),
        ("NEEDS_HUMAN", "ACTIVE", "VERIFIED", "past", "needs_review"),
        ("FAILED_TERMINAL", "ACTIVE", "VERIFIED", "past", "failed"),
        ("READY", "PAUSED", "VERIFIED", "past", "paused"),
        ("READY", "ACTIVE", "NEEDS_REVIEW", "past", "source_review"),
        ("CANCELLED", "STOPPED", "VERIFIED", "past", None),
    ],
)
def test_scholar_job_counts_distinguish_blockers(status, parent, identity, scheduled_at, expected):
    now = datetime(2026, 12, 3, 8, tzinfo=UTC).isoformat()
    times = {
        "past": datetime(2026, 12, 3, 7, tzinfo=UTC).isoformat(),
        "future": datetime(2026, 12, 3, 9, tzinfo=UTC).isoformat(),
    }
    time = times[scheduled_at]
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.row_factory = sqlite3.Row
        job = conn.execute("""
            SELECT ? AS status, ? AS parent, 'BUILD_PROFILE' AS kind,
                   ? AS available_at, ? AS lease_until
        """, (status, parent, time, time)).fetchone()
        paper = conn.execute("SELECT ? AS identity_status", (identity,)).fetchone()
    assert _job_bucket(job, paper, now) == expected



@pytest.mark.parametrize(
    ("kind", "status", "file_id", "parse_id", "profiles", "resolved"),
    [
        ("BUILD_PROFILE", "FAILED_TERMINAL", "f1", "r1", {("p1", "f1", "r1")}, True),
        ("BUILD_PROFILE", "FAILED_TERMINAL", "f1", "r1", {("p1", "f1", "r2")}, False),
        ("BUILD_PROFILE", "FAILED_TERMINAL", "f1", None, {("p1", "f1", "r1")}, False),
        ("BUILD_PROFILE", "NEEDS_HUMAN", "f1", "r1", {("p1", "f1", "r1")}, False),
        ("SKELETON", "FAILED_TERMINAL", "f1", "r1", {("p1", "f1", "r1")}, False),
    ],
)
def test_resolved_profile_failure_requires_exact_current_source(
    kind, status, file_id, parse_id, profiles, resolved
):
    job = {"kind": kind, "status": status, "paper_id": "p1",
           "file_version_id": file_id, "parse_run_id": parse_id}
    assert _resolved_profile_failure(job, profiles) is resolved
