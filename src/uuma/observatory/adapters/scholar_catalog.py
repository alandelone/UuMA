"""Read-only progress accounting for the Scholar Catalog."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from datetime import UTC, datetime
from typing import Any

DEEP_STAGES = ("SKELETON", "SKELETON_VIEW", "SKELETON_PURPOSE")
JOB_STAGES = ("LOCATE_PDF", "PARSE_PDF", "BUILD_PROFILE", *DEEP_STAGES)
JOB_COUNTS = ("queued", "running")
WAIT_COUNTS = (
    "needs_review", "failed", "waiting_dependency", "retry_wait", "resource_wait",
    "recovery_pending", "paused", "source_review", "held",
)

PAPERS = """
SELECT p.paper_id, f.file_version_id, f.identity_status, a.action_id AS source_epoch,
       pr.parse_run_id, r.run_id, d.job_id AS skeleton_job, cv.job_id AS content_job,
       pj.job_id AS purpose_job, json_extract(d.result_json, '$.skeleton_id') AS skeleton_id,
       json_extract(pj.judgment_json, '$.value_state') AS purpose_value,
       EXISTS(SELECT 1 FROM catalog_quarantine q WHERE q.paper_id=p.paper_id) AS quarantined
FROM papers p
LEFT JOIN source_file_versions f ON f.file_version_id=(
  SELECT file_version_id FROM source_file_versions
  WHERE paper_id=p.paper_id AND mime_type='application/pdf'
  ORDER BY created_at DESC, file_version_id DESC LIMIT 1
)
LEFT JOIN catalog_review_actions a ON a.rowid=(
  SELECT rowid FROM catalog_review_actions WHERE file_version_id=f.file_version_id
  AND action_kind IN ('APPROVE_IDENTITY','REOPEN_IDENTITY') ORDER BY rowid DESC LIMIT 1
)
LEFT JOIN parse_runs pr ON pr.parse_run_id=(
  SELECT parse_run_id FROM parse_runs
  WHERE file_version_id=f.file_version_id AND f.identity_status='VERIFIED' AND status='SUCCEEDED'
  AND json_type(artifact_manifest_json)='object'
  AND COALESCE(json_type(artifact_manifest_json, '$.publication'), 'object')='object'
  AND (a.action_id IS NULL OR
       json_extract(artifact_manifest_json, '$.publication.source_identity_epoch')=a.action_id OR
       (json_type(artifact_manifest_json, '$.publication.source_identity_epoch') IS NULL
        AND a.action_kind='APPROVE_IDENTITY' AND julianday(started_at)>julianday(a.created_at)))
  ORDER BY completed_at DESC, parse_run_id DESC LIMIT 1
)
LEFT JOIN catalog_understanding_runs r ON r.run_seq=(
  SELECT run_seq FROM catalog_understanding_runs candidate
  WHERE candidate.paper_id=p.paper_id AND candidate.parse_run_id=pr.parse_run_id
    AND candidate.file_version_id=f.file_version_id
    AND EXISTS(SELECT 1 FROM catalog_understanding_publications pub WHERE pub.run_id=candidate.run_id)
  ORDER BY run_seq DESC LIMIT 1
)
LEFT JOIN catalog_reading_jobs d ON d.job_id=(
  SELECT job_id FROM catalog_reading_jobs candidate
  WHERE candidate.paper_id=p.paper_id AND candidate.parse_run_id=pr.parse_run_id
    AND candidate.job_type='SKELETON' AND candidate.status='SUCCEEDED'
    AND EXISTS(SELECT 1 FROM paper_skeletons sk
               WHERE sk.skeleton_id=json_extract(candidate.result_json, '$.skeleton_id'))
  ORDER BY EXISTS(
    SELECT 1 FROM catalog_deep_requests req
    JOIN catalog_skeleton_view_requests v USING (request_id)
    JOIN catalog_skeleton_content_views view ON view.job_id=v.content_job_id
      AND view.skeleton_id=json_extract(candidate.result_json, '$.skeleton_id')
    JOIN catalog_skeleton_purpose_judgments judge ON judge.job_id=v.purpose_job_id
      AND judge.view_id=view.view_id
    WHERE req.job_id=candidate.job_id
  ) DESC, candidate.rowid DESC LIMIT 1
)
LEFT JOIN catalog_skeleton_view_requests v ON v.rowid=(
  SELECT view.rowid FROM catalog_skeleton_view_requests view
  JOIN catalog_deep_requests req USING (request_id)
  WHERE req.job_id=d.job_id
  ORDER BY EXISTS(
             SELECT 1 FROM catalog_skeleton_purpose_judgments j
             JOIN catalog_skeleton_content_views c ON c.view_id=j.view_id
             WHERE j.job_id=view.purpose_job_id AND c.job_id=view.content_job_id
           ) DESC,
           EXISTS(SELECT 1 FROM catalog_skeleton_content_views c
                  WHERE c.job_id=view.content_job_id) DESC, view.rowid DESC LIMIT 1
)
LEFT JOIN catalog_skeleton_content_views cv ON cv.job_id=v.content_job_id
  AND cv.skeleton_id=json_extract(d.result_json, '$.skeleton_id')
LEFT JOIN catalog_skeleton_purpose_judgments pj ON pj.job_id=v.purpose_job_id AND pj.view_id=cv.view_id
"""

JOBS = """
SELECT j.paper_id, 'PARSE_PDF' AS kind, j.status, i.state AS parent,
       j.file_version_id, json_extract(j.input_json, '$.source_epoch') AS source_epoch,
       NULL AS parse_run_id, j.lease_until, j.available_at, 1 AS check_epoch
FROM catalog_source_jobs j JOIN catalog_reading_intents i USING (intent_id)
UNION ALL
SELECT j.paper_id, j.job_type, j.status, i.state, NULL, NULL, j.parse_run_id,
       j.lease_until, j.available_at, 0
FROM catalog_reading_jobs j JOIN catalog_reading_intents i USING (intent_id)
UNION ALL
SELECT j.paper_id, j.job_type, j.status, c.status,
       json_extract(j.input_json, '$.file_version_id'), NULL,
       json_extract(j.input_json, '$.parse_run_id'), j.lease_expires_at, j.available_at, 0
FROM acquisition_jobs j JOIN collections c USING (collection_id)
WHERE NOT (
    j.job_type='LOCATE_PDF' AND j.status='FAILED_TERMINAL'
    AND COALESCE(j.rule_version, '') LIKE 'public-repository-v%'
    AND json_extract(j.input_json, '$.browser_request_id') IS NOT NULL
    AND EXISTS (
        SELECT 1 FROM acquisition_jobs newer
        WHERE newer.job_type='LOCATE_PDF' AND newer.rule_version LIKE 'public-repository-v%'
          AND json_extract(newer.input_json, '$.browser_request_id') =
              json_extract(j.input_json, '$.browser_request_id')
          AND (newer.created_at > j.created_at OR
               (newer.created_at = j.created_at AND newer.job_id > j.job_id))
    )
)
"""


def _job_bucket(job: sqlite3.Row, paper: sqlite3.Row, observed_at: str) -> str | None:
    status = job["status"]
    if status in {"SUCCEEDED", "SKIPPED", "CANCELLED"}:
        return None
    if status == "FAILED_TERMINAL":
        return "failed"
    if job["parent"] in {"PAUSED", "STOPPED"}:
        return "paused"
    if job["parent"] != "ACTIVE":
        return "held"
    if status == "NEEDS_HUMAN":
        return "needs_review"
    if job["kind"] != "LOCATE_PDF" and paper["identity_status"] != "VERIFIED":
        return "source_review"
    if status in {"WAITING_DEPENDENCY", "RETRY_WAIT", "RESOURCE_WAIT", "RECOVERY_PENDING"}:
        return status.lower()
    if status == "READY":
        available_at = job["available_at"]
        return "retry_wait" if available_at and available_at > observed_at else "queued"
    if status == "RUNNING":
        lease = job["lease_until"]
        return "recovery_pending" if lease and lease <= observed_at else "running"
    return "held"


def _resolved_profile_failure(job: sqlite3.Row, profiles: set[tuple]) -> bool:
    return bool(
        job["status"] == "FAILED_TERMINAL" and job["kind"] == "BUILD_PROFILE"
        and job["file_version_id"] and job["parse_run_id"]
        and (job["paper_id"], job["file_version_id"], job["parse_run_id"]) in profiles
    )


def _pdf_acquisition(conn: sqlite3.Connection, papers: dict[str, sqlite3.Row]) -> dict[str, Any]:
    """Expose the current browser and search evidence for papers without a verified PDF."""
    missing = {key: row for key, row in papers.items()
               if not row["quarantined"] and row["identity_status"] != "VERIFIED"}
    items = {row["paper_id"]: {"paper_id": row["paper_id"], "title": row["title"],
                               "doi": row["doi"], "identity_status": missing[row["paper_id"]]["identity_status"],
                               "browser": [], "searches": []}
             for row in conn.execute("SELECT paper_id,title,doi FROM papers") if row["paper_id"] in missing}
    def decoded(value: str | None) -> dict[str, Any]:
        try:
            parsed = json.loads(value or "{}")
            return parsed if isinstance(parsed, dict) else {}
        except (ValueError, TypeError):
            return {}

    for row in conn.execute("""SELECT r.paper_id,r.request_id,r.status,r.error_json,r.updated_at,
                                      c.collection_id,c.name AS collection,c.status AS collection_status
                               FROM browser_acquisition_requests r
                               JOIN collections c ON c.collection_id=r.collection_id
                               ORDER BY r.updated_at DESC"""):
        if row["paper_id"] not in items:
            continue
        error = decoded(row["error_json"])
        items[row["paper_id"]]["browser"].append({
            "request_id": row["request_id"], "status": row["status"],
            "collection": row["collection"], "collection_status": row["collection_status"],
            "code": error.get("code"), "scope": error.get("scope"),
            "reason": error.get("reason"), "updated_at": row["updated_at"],
        })
    seen: set[tuple[str, str]] = set()
    for row in conn.execute("""SELECT j.paper_id,j.job_id,j.status,j.rule_version,j.input_json,
                                      j.result_json,j.last_error_code,j.last_error_detail,j.available_at,
                                      c.collection_id,c.name AS collection,c.status AS collection_status
                               FROM acquisition_jobs j JOIN collections c ON c.collection_id=j.collection_id
                               WHERE j.job_type='LOCATE_PDF' ORDER BY j.updated_at DESC,j.job_id DESC"""):
        paper_id = row["paper_id"]
        if paper_id not in items:
            continue
        source = decoded(row["input_json"])
        key = (paper_id, source.get("browser_request_id") or row["collection_id"])
        if key in seen:
            continue
        seen.add(key)
        result = decoded(row["result_json"])
        failure = decoded(row["last_error_detail"])
        evidence = result if result.get("search_attempts") or result.get("candidates") else failure
        items[paper_id]["searches"].append({
            "job_id": row["job_id"], "request_id": source.get("browser_request_id"),
            "status": row["status"], "result": result.get("status") or failure.get("status"),
            "error_code": row["last_error_code"], "available_at": row["available_at"],
            "collection": row["collection"], "collection_status": row["collection_status"],
            "search_attempts": evidence.get("search_attempts", []),
            "candidates": evidence.get("candidates", []),
        })
    return {"papers": sorted(items.values(), key=lambda item: (item["title"].casefold(), item["paper_id"]))}


def catalog_progress(conn: sqlite3.Connection) -> dict[str, Any]:
    """Count recorded milestones per paper and unfinished jobs per stage."""
    observed_at = datetime.now(UTC).isoformat()
    papers = {row["paper_id"]: row for row in conn.execute(PAPERS)}
    active = [row for row in papers.values() if not row["quarantined"]]
    profile_table = conn.execute("""
        SELECT 1 FROM sqlite_master WHERE type='table' AND name='catalog_research_profiles'
    """).fetchone()
    profiles = set()
    if profile_table:
        profiles = {tuple(row) for row in conn.execute("""
            SELECT paper_id, file_version_id, parse_run_id FROM catalog_research_profiles
        """)}
    milestones = [
        ("METADATA", lambda row: True),
        ("LOCATE_PDF", lambda row: row["identity_status"] == "VERIFIED"),
        ("PARSE_PDF", lambda row: bool(row["parse_run_id"])),
        ("BUILD_PROFILE", lambda row: bool(row["parse_run_id"]) and (
            row["paper_id"], row["file_version_id"], row["parse_run_id"]
        ) in profiles),
        ("SKELETON", lambda row: bool(row["skeleton_job"])),
        ("SKELETON_VIEW", lambda row: bool(row["content_job"])),
        ("SKELETON_PURPOSE", lambda row: bool(row["run_id"] and row["purpose_job"])),
    ]
    statuses: dict[str, Counter] = {kind: Counter() for kind in JOB_STAGES}
    deep_requested = set()
    for job in conn.execute(JOBS):
        paper = papers.get(job["paper_id"])
        kind = job["kind"]
        if paper is None or paper["quarantined"] or kind not in statuses:
            continue
        if (
            (job["file_version_id"] and job["file_version_id"] != paper["file_version_id"])
            or (job["parse_run_id"] and job["parse_run_id"] != paper["parse_run_id"])
            or (job["check_epoch"] and job["source_epoch"] != paper["source_epoch"])
        ):
            continue
        if kind in DEEP_STAGES:
            deep_requested.add(job["paper_id"])
        bucket = _job_bucket(job, paper, observed_at)
        if _resolved_profile_failure(job, profiles):
            # A profile for the exact source resolves this historical failure.
            continue
        if bucket:
            statuses[kind][bucket] += 1

    dispositions: dict[str, set[str]] = {}
    for row in conn.execute("""
        SELECT r.paper_id, r.run_id, json_extract(j.judgment_json, '$.reading_disposition') AS value
        FROM catalog_reading_judgments j JOIN catalog_understanding_runs r USING (run_id)
        WHERE json_extract(j.purpose_json, '$.kind')='LIBRARY_OVERVIEW'
          AND EXISTS(SELECT 1 FROM catalog_understanding_publications pub
                     WHERE pub.judgment_id=j.judgment_id AND pub.run_id=r.run_id)
    """):
        paper = papers.get(row["paper_id"])
        if paper and not paper["quarantined"] and paper["run_id"] == row["run_id"]:
            dispositions.setdefault(row["paper_id"], set()).add(row["value"])

    screened_out = conn.execute("""
        SELECT COUNT(DISTINCT paper_id) FROM (
          SELECT a.paper_id, json_extract(a.result_json, '$.category') AS category,
                 ROW_NUMBER() OVER (
                     PARTITION BY a.paper_id,s.collection_id ORDER BY a.created_at DESC,a.rowid DESC
                 ) AS latest
          FROM paper_assessments a JOIN screening_input_snapshots s USING (assessment_id)
          WHERE a.assessment_type='SCREEN'
            AND NOT EXISTS(SELECT 1 FROM catalog_quarantine q WHERE q.paper_id=a.paper_id)
        ) WHERE latest=1 AND category='IRRELEVANT'
    """).fetchone()[0]
    skeleton_ids = {row["skeleton_id"] for row in active if row["skeleton_id"]}
    units = Counter()
    for row in conn.execute("""
        SELECT skeleton_id, COUNT(*) AS total,
               SUM(json_type(layer1_json, '$.propositions')='array'
                   AND json_array_length(layer1_json, '$.propositions')=0) AS without_propositions
        FROM skeleton_units GROUP BY skeleton_id
    """):
        if row["skeleton_id"] in skeleton_ids:
            units["total"] += row["total"]
            units["without_propositions"] += row["without_propositions"] or 0

    return {
        "available": True,
        "observed_at": observed_at,
        "total_papers": len(papers),
        "active_papers": len(active),
        "quarantined": len(papers) - len(active),
        "pdf_acquisition": _pdf_acquisition(conn, papers),
        "stages": [
            {"kind": kind,
             "completed": (
                 None if kind == "BUILD_PROFILE" and not profile_table
                 else sum(test(row) for row in active)
             ),
             **{status: statuses.get(kind, {}).get(status, 0)
                for status in (*JOB_COUNTS, *WAIT_COUNTS)}}
            for kind, test in milestones
        ],
        "without_pdf": sum(row["file_version_id"] is None for row in active),
        "pdf_needs_review": sum(
            bool(row["file_version_id"]) and row["identity_status"] == "NEEDS_REVIEW"
            for row in active
        ),
        "deep_recommended_unrequested": sum(
            value == {"DEEPER_RECOMMENDED"} and paper_id not in deep_requested
            for paper_id, value in dispositions.items()
        ),
        "initial_sufficient": sum(value == {"INITIAL_SUFFICIENT"} for value in dispositions.values()),
        "needs_more_information": sum(
            value == {"MORE_INFORMATION_REQUIRED"} for value in dispositions.values()
        ),
        "screened_out": screened_out,
        "not_useful_for_purpose": sum(row["purpose_value"] == "NOT_USEFUL" for row in active),
        "units": {"total": units["total"], "without_propositions": units["without_propositions"]},
    }
