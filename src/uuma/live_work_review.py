"""Use the human Graph credential to review the exact Live Work delivery."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from urllib.parse import quote

from .service import ConflictError
from .yonc_assignments import YoncAssignmentClient


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("assignment_id")
    parser.add_argument("--decision", choices=("accept", "request_changes"))
    parser.add_argument("--delivery-id")
    parser.add_argument("--result-digest")
    parser.add_argument("--note")
    parser.add_argument("--operation-id", help="Stable ID for this decision, including retries")
    args = parser.parse_args()
    if args.decision and not all((
        args.delivery_id, args.result_digest, args.note, args.operation_id,
    )):
        parser.error("A decision needs its delivery ID, result digest, note and operation ID.")
    token_file = os.getenv("YONC_USER_REVIEW_TOKEN_FILE")
    if not token_file:
        parser.error("Set YONC_USER_REVIEW_TOKEN_FILE to the protected human credential file.")
    path = "/api/v2/assignments/" + quote(args.assignment_id, safe="")
    try:
        client = YoncAssignmentClient(
            os.getenv("YONC_API_URL", "http://127.0.0.1:8766"),
            Path(token_file).read_text(encoding="utf-8-sig").strip(),
        )
        detail = client.request(path)
        if args.decision:
            previous = next(
                (row for row in detail["history"] if row["operation_id"] == args.operation_id),
                None,
            )
            if previous:
                # Reuse the original preconditions if the first response was lost.
                payload = previous["payload"]
                revision = payload["expected_revision"]
                graph_version = payload["expected_graph_version"]
            else:
                revision = detail["assignment"]["revision"]
                graph_version = detail["graph_version"]
            detail = client.request(path + "/reviews", {
                "operation_id": args.operation_id,
                "delivery_id": args.delivery_id,
                "result_digest": args.result_digest,
                "decision": args.decision,
                "note": args.note,
                "expected_revision": revision,
                "expected_graph_version": graph_version,
            })
    except (OSError, ValueError, ConflictError) as exc:
        parser.exit(1, f"Review request failed: {exc}\n")
    print(json.dumps(detail, indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
