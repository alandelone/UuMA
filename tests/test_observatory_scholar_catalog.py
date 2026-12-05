import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime

import pytest

from uuma.observatory.adapters.scholar_catalog import (
    JOBS,
    _job_bucket,
    _pdf_acquisition,
    _resolved_profile_failure,
)


def test_pdf_job_counts_exclude_superseded_failure_but_keep_other_requests():
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.executescript("""
            CREATE TABLE catalog_source_jobs(paper_id, status, input_json, file_version_id,
                lease_until, available_at, intent_id);
            CREATE TABLE catalog_reading_intents(intent_id, state);
            CREATE TABLE catalog_reading_jobs(paper_id, job_type, status, parse_run_id,
                lease_until, available_at, intent_id);
            CREATE TABLE collections(collection_id, status);
            CREATE TABLE acquisition_jobs(paper_id, job_type, status, input_json,
                lease_expires_at, available_at, collection_id, rule_version, created_at, job_id);
            INSERT INTO collections VALUES('c', 'ACTIVE');
            INSERT INTO acquisition_jobs VALUES
              ('p', 'LOCATE_PDF', 'FAILED_TERMINAL', '{"browser_request_id":"r"}',
               NULL, NULL, 'c', 'public-repository-v3', '2026-01-01', 'old'),
              ('p', 'LOCATE_PDF', 'RETRY_WAIT', '{"browser_request_id":"r"}',
               NULL, NULL, 'c', 'public-repository-v3', '2026-01-02', 'new'),
              ('p', 'LOCATE_PDF', 'FAILED_TERMINAL', '{"browser_request_id":"other"}',
               NULL, NULL, 'c', 'public-repository-v3', '2026-01-01', 'other');
        """)
        rows = conn.execute(JOBS).fetchall()
    assert sorted(row[2] for row in rows) == ['FAILED_TERMINAL', 'RETRY_WAIT']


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


def test_pdf_acquisition_distinguishes_browser_receipts_from_search_results():
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.row_factory = sqlite3.Row
        conn.executescript("""
            CREATE TABLE papers(paper_id TEXT, title TEXT, doi TEXT);
            CREATE TABLE collections(collection_id TEXT, name TEXT, status TEXT);
            CREATE TABLE browser_acquisition_requests(paper_id TEXT,request_id TEXT,status TEXT,
                error_json TEXT,updated_at TEXT,collection_id TEXT);
            CREATE TABLE acquisition_jobs(paper_id TEXT,job_id TEXT,status TEXT,rule_version TEXT,
                input_json TEXT,result_json TEXT,last_error_code TEXT,last_error_detail TEXT,
                available_at TEXT,collection_id TEXT,job_type TEXT,updated_at TEXT);
            INSERT INTO papers VALUES('p1','Needs PDF','10.1/a'),('p2','Verified','10.1/b');
            INSERT INTO collections VALUES('c1','Active collection','ACTIVE'),('c2','Paused collection','PAUSED');
            INSERT INTO browser_acquisition_requests VALUES('p1','r1','COMPLETED',NULL,'2026-01-01','c1');
            INSERT INTO browser_acquisition_requests VALUES('p1','r2','UNOBTAINABLE',
                '{"scope":"publisher_download","code":"USER_SKIPPED_PUBLISHER"}','2026-01-02','c2');
        """)
        failure = {"status": "SEARCH_INCOMPLETE", "search_attempts": [
            {"provider": "public-index", "outcome": "RATE_LIMIT", "http_status": 429},
        ]}
        for job, updated, detail in [("old", "2026-01-01", "{}"),
                                     ("current", "2026-01-02", json.dumps(failure))]:
            conn.execute("INSERT INTO acquisition_jobs VALUES(?,?,?,?,?,?,?,?,?,?,?,?)", (
                "p1", job, "RETRY_WAIT", "public-repository-v3", '{"browser_request_id":"r1"}',
                None, "REPOSITORY_SEARCH_RETRY", detail, "2026-01-03", "c1", "LOCATE_PDF", updated,
            ))
        papers = {"p1": {"quarantined": False, "identity_status": None},
                  "p2": {"quarantined": False, "identity_status": "VERIFIED"}}
        result = _pdf_acquisition(conn, papers)
    assert len(result["papers"]) == 1
    paper = result["papers"][0]
    assert {row["status"] for row in paper["browser"]} == {"COMPLETED", "UNOBTAINABLE"}
    assert paper["searches"][0]["job_id"] == "current"
    assert paper["searches"][0]["result"] == "SEARCH_INCOMPLETE"
    assert paper["searches"][0]["search_attempts"][0]["outcome"] == "RATE_LIMIT"
