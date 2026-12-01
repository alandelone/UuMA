"""Project execution shared by Livechat and the Yonc Daily workspace."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from json import dumps
from typing import Any
from urllib.parse import quote

from .a2a_client import send_run
from .control_client import ControlClient
from .models import RunRegistration
from .runtime_registry import RuntimeRegistry
from .service import ConflictError, ControlPlane
from .yonc_assignments import YoncAssignmentBridge, YoncAssignmentClient

OPEN_ASSIGNMENTS = (
    "PROPOSED", "QUEUED", "ASSIGNED", "RUNNING", "AWAITING_USER_REVIEW",
    "CHANGES_REQUESTED", "CANCEL_REQUESTED",
)
WAITING = {"WAITING_ASYNC", "WAITING_PHYSICAL", "BLOCKED", "APPROVAL_NEEDED"}
READY = {"READY", "IN_PROGRESS", "UNCLEAR"}
RUN_PREFIX = "run_live_work_"
WAIT_PREFIX = "live-work-wait:"


def _physical_wait(node: dict) -> str | None:
    reason = node.get("status_reason") or ""
    if node["status"] == "BLOCKED" and reason.startswith(WAIT_PREFIX):
        timestamp = reason[len(WAIT_PREFIX):].split("\n", 1)[0]
        try:
            if datetime.fromisoformat(timestamp).tzinfo is not None:
                return timestamp
        except ValueError:
            pass
    return None


def project_actions(
    graph: dict, assignments: list[dict], active_id: str | None,
) -> list[dict]:
    nodes = {node["id"]: node for node in graph["nodes"]}
    active_assignments = {entry["node_id"]: entry for entry in assignments}
    parents = set()
    blocked = set()
    for edge in graph["edges"]:
        source, target = edge["source_id"], edge["target_id"]
        if edge["relation"] == "contains":
            parents.add(source)
        if (
            edge["relation"] == "depends_on" and edge.get("required", True)
            and nodes.get(target, {}).get("status") != "DONE"
        ):
            blocked.add(source)

    actions = []
    for node_id, node in nodes.items():
        if (
            node_id in parents or node["work_type"] != "ACTION" or node.get("archived")
            or node["status"] in {"DONE", "CANCELLED", "SUPERSEDED"}
        ):
            continue
        tags = node.get("tags") or {}
        lineage = [node_id]
        while (parent := nodes.get(nodes[lineage[-1]].get("parent_id"))) is not None:
            if parent["id"] in lineage:
                raise ConflictError("Project Graph contains a parent cycle.")
            lineage.append(parent["id"])
        project_id = lineage[-1]
        chain_id = tags.get("live_chain")
        if not isinstance(chain_id, str) or not chain_id:
            chain_id = lineage[-2] if len(lineage) > 1 else node_id
        entry = active_assignments.get(node_id)
        executor = "AI_WORKER" if entry else tags.get("live_executor", "HUMAN_PHYSICAL")
        mode = tags.get("live_mode", "ANY")
        if executor not in ("AI_WORKER", "AGENT_VERBAL", "HUMAN_PHYSICAL"):
            executor = "HUMAN_PHYSICAL"
        if mode not in ("VOICE_ONLY", "AT_DESK", "ON_SITE", "ANY"):
            mode = "ANY"
        wait_until = _physical_wait(node)
        missing = [
            field for field in ("description", "start_cue", "done_when") if not node.get(field)
        ]
        state = "IN_PROGRESS" if node_id == active_id else "READY"
        if wait_until:
            state = "WAITING_PHYSICAL"
        elif node_id in blocked or node["status"] == "BLOCKED":
            state = "BLOCKED"
        elif missing:
            state = "UNCLEAR"
        elif executor == "AI_WORKER" and not entry:
            state = "APPROVAL_NEEDED"
        if entry:
            assignment_state = entry["state"]
            if assignment_state == "AWAITING_USER_REVIEW":
                state = "REVIEW_NEEDED"
            elif assignment_state in {"RUNNING", "CANCEL_REQUESTED"}:
                state = "WAITING_ASYNC"
            elif assignment_state in {"PROPOSED", "CHANGES_REQUESTED"} and state in READY:
                state = "APPROVAL_NEEDED"
        actions.append({
            "node_id": node_id,
            "title": node["title"],
            "project_id": project_id,
            "project_title": nodes[project_id]["title"],
            "portfolio_role": nodes[project_id].get("portfolio_role"),
            "chain_id": chain_id,
            "mode": mode,
            "executor": executor,
            "status": state,
            "deadline": node.get("deadline") or node.get("planned_end"),
            "scope": {
                "objective": node.get("description"),
                "start_cue": node.get("start_cue"),
                "inputs": node.get("inputs", []),
                "done_when": node.get("done_when"),
                "missing": missing,
            },
            "assignment_id": entry["id"] if entry else None,
            "delivery_id": entry.get("current_delivery_id") if entry else None,
            "time_taken": node.get("observed_work_seconds", 0),
            "wait_until": wait_until,
        })
    return actions


def recommend_action(
    actions: list[dict], daily: dict, mode: str, project_id: str | None = None,
) -> dict | None:
    active_id = (daily.get("active") or {}).get("node_id")
    previous_id = (daily.get("intervals") or [{}])[-1].get("node_id")
    parked_chain = next((
        action["chain_id"] for action in actions
        if action["node_id"] == (active_id or previous_id) and action["status"] in WAITING
    ), None)
    candidates = [
        action for action in actions
        if action["status"] in READY and (mode == "ANY" or action["mode"] in {mode, "ANY"})
        and action["portfolio_role"] != "PARKED"
        and (not project_id or action["project_id"] == project_id)
    ]
    candidates.sort(key=lambda action: (
        action["node_id"] != active_id,
        action["status"] == "UNCLEAR",
        action["chain_id"] == parked_chain,
        {"MAIN": 0, "SUPPORT": 1}.get(action["portfolio_role"], 2),
        action["deadline"] or "9999",
        action["node_id"],
    ))
    return next(iter(candidates), None)


class LiveWorkLoop:
    def __init__(self, control: ControlPlane | ControlClient, graph: YoncAssignmentClient):
        self.control = control
        self.graph = graph
        self.bridge = YoncAssignmentBridge(control, graph)

    def _read_graph(self) -> tuple[dict, list[dict]]:
        graph = self.graph.request("/api/v2/graph")
        assignments = []
        for state in OPEN_ASSIGNMENTS:
            batch = self.graph.request(f"/api/v2/assignments?state={state}&limit=200")
            if batch["graph_version"] != graph["graph_version"]:
                raise ConflictError("Project Graph changed. Refresh the live work snapshot.")
            if len(batch["assignments"]) == 200:
                raise ConflictError(f"Too many {state} assignments to select safely.")
            assignments.extend(batch["assignments"])
        return graph, assignments

    def reconcile(self) -> list[str]:
        """Relay durable results and human reviews, including between calls."""
        errors = []
        for run in self.control.list_runs(status="REVIEW"):
            if not run["run_id"].startswith(RUN_PREFIX):
                continue
            task = self.control.require_task(run["task_id"])
            key = (task["contract"].get("idempotency_key") or "").split(":")
            if len(key) != 4 or key[0] != "yonc":
                continue
            assignment_id = key[2]
            try:
                detail = self.graph.request("/api/v2/assignments/" + quote(assignment_id, safe=""))
                assignment = detail["assignment"]
                if assignment["database_id"] != key[1] or assignment["uuma_run_id"] != run["run_id"]:
                    errors.append(assignment_id)
                    continue
                delivery = next((
                    item for item in detail["deliveries"]
                    if item["id"] == assignment["current_delivery_id"]
                ), None)
                if assignment["state"] == "ACCEPTED" or (
                    assignment["state"] in {"RUNNING", "AWAITING_USER_REVIEW", "CHANGES_REQUESTED"}
                    and (not delivery or delivery["result_digest"] != run["result_digest"])
                ):
                    self.bridge.sync(assignment_id)
            except (ConflictError, OSError):
                errors.append(assignment_id)
        return errors

    def snapshot(self, mode: str = "AT_DESK", project_id: str | None = None) -> dict[str, Any]:
        if mode not in {"AT_DESK", "ON_SITE", "VOICE_ONLY", "ANY"}:
            raise ValueError("Unknown work context.")
        errors = self.reconcile()
        graph, assignments = self._read_graph()
        daily = self.graph.request("/api/v2/daily")
        active_id = (daily.get("active") or {}).get("node_id")
        actions = project_actions(graph, assignments, active_id)
        runs = {
            entry["id"]: entry["uuma_run_id"] for entry in assignments
            if entry["state"] == "RUNNING" and (entry["uuma_run_id"] or "").startswith(RUN_PREFIX)
        }
        for action in actions:
            run_id = runs.get(action["assignment_id"])
            if not run_id:
                continue
            run_state = self.control.require_run(run_id)["status"]
            if run_state in {"FAILED", "CANCELLED", "BLOCKED", "PAUSED", "SUPERSEDED"}:
                action["status"] = "BLOCKED"
            action["run_status"] = run_state
        active = next((action for action in actions if action["node_id"] == active_id), None)
        return {
            "graph_version": graph["graph_version"],
            "focus_revision": daily["revision"],
            "active": active,
            "next": recommend_action(actions, daily, mode, project_id),
            "reviews": [action for action in actions if action["status"] == "REVIEW_NEEDED"],
            "check_waits": [
                action for action in actions
                if action["wait_until"] and datetime.fromisoformat(action["wait_until"])
                <= datetime.now(UTC)
            ],
            "waiting": [action for action in actions if action["status"] in WAITING],
            "sync_conflicts": errors,
        }

    def focus(self, node_id: str, expected_revision: int) -> dict:
        daily = self.graph.request("/api/v2/daily")
        active = daily.get("active") or {}
        if active.get("node_id") == node_id and active.get("kind") == "task":
            return {"revision": daily["revision"], "node_id": node_id}
        if daily["revision"] != expected_revision:
            raise ConflictError("Daily focus changed. Read the current focus before switching.")
        graph, assignments = self._read_graph()
        actions = project_actions(graph, assignments, active.get("node_id"))
        if not any(
            action["node_id"] == node_id and action["status"] in {"READY", "IN_PROGRESS"}
            for action in actions
        ):
            raise ConflictError("Action is not ready for focus.")
        receipt = self.graph.request("/api/v2/daily/activity", {
            "expected_revision": expected_revision, "kind": "task", "node_id": node_id,
        })
        return {"revision": receipt["revision"], "node_id": node_id}

    def _release_focus(self, node_id: str) -> bool:
        try:
            daily = self.graph.request("/api/v2/daily")
            if (daily.get("active") or {}).get("node_id") == node_id:
                self.graph.request("/api/v2/daily/activity", {
                    "expected_revision": daily["revision"], "kind": "pause",
                })
        except (ConflictError, OSError):
            # The Graph commit is authoritative. Do not undo it to recover Daily focus.
            return False
        return True

    def save_scope(self, node_id: str, revision: int, scope: dict) -> dict:
        graph, assignments = self._read_graph()
        if graph["graph_version"] != revision:
            raise ConflictError("Scope changed in Yonc. Read the current Graph before saving.")
        if not any(
            action["node_id"] == node_id and not action["assignment_id"]
            for action in project_actions(graph, assignments, None)
        ):
            raise ConflictError("A current, unassigned Action is required to save scope.")
        response = self.graph.request(
            "/api/v2/nodes/" + quote(node_id, safe=""),
            {**scope, "expected_graph_version": revision},
            method="PATCH",
        )
        return {"node_id": node_id, "graph_version": response["graph_version"]}

    def physical_wait(
        self, node_id: str, revision: int, operation_id: str, note: str,
        until: datetime | None,
    ) -> dict:
        graph, assignments = self._read_graph()
        action = next((
            item for item in project_actions(graph, assignments, None)
            if item["node_id"] == node_id and item["executor"] == "HUMAN_PHYSICAL"
        ), None)
        if action is None:
            raise ConflictError("A current human Action is required.")
        reason = note
        if until is not None:
            now = datetime.now(UTC)
            if graph["graph_version"] == revision and not (
                now < until <= now + timedelta(days=7)
            ):
                raise ValueError("The wait time must be in the next seven days.")
            reason = WAIT_PREFIX + until.astimezone(UTC).isoformat() + "\n" + note
        if graph["graph_version"] == revision and (
            (until is not None and action["status"] != "READY")
            or (until is None and action["status"] != "WAITING_PHYSICAL")
        ):
            raise ConflictError("This Action cannot enter or leave a physical wait.")
        result = self._action_decision(
            node_id, revision, operation_id, "block" if until is not None else "unblock", reason,
        )
        parked = until is not None and _physical_wait(result["node"]) == (
            until.astimezone(UTC).isoformat()
        )
        return {
            "node_id": node_id, "graph_version": result["graph_version"],
            "operation_id": operation_id,
            "focus_released": self._release_focus(node_id) if parked else None,
        }

    def _action_decision(
        self, node_id: str, revision: int, operation_id: str, decision: str, note: str,
    ) -> dict:
        return self.graph.request("/api/v2/execution/action-decisions", {
            "operation_id": operation_id,
            "node_id": node_id,
            "action": decision,
            "actor": "live_work",
            "decision_origin": {"source": "live_work", "operation_id": operation_id},
            "reason": note,
            "expected_graph_version": revision,
        })

    def complete(self, node_id: str, revision: int, operation_id: str, note: str) -> dict:
        graph, assignments = self._read_graph()
        action = next((
            item for item in project_actions(graph, assignments, None)
            if item["node_id"] == node_id and item["executor"] != "AI_WORKER"
            and item["status"] in {"READY", "WAITING_PHYSICAL"}
        ), None)
        if not action:
            key = quote(operation_id, safe="")
            # A closed action is absent from the projection. Recover only its own DONE receipt.
            receipt = self.graph.request(f"/api/v2/execution/receipts/{key}")["receipt"]
            if receipt["node_id"] != node_id or receipt["action"] != "done":
                raise ConflictError("This operation belongs to a different Action decision.")
        result = self._action_decision(node_id, revision, operation_id, "done", note)
        return {
            "node_id": node_id, "graph_version": result["graph_version"],
            "operation_id": operation_id, "status": result["node"]["status"],
        }

    def record_note(self, node_id: str, revision: int, operation_id: str, text: str) -> dict:
        graph, assignments = self._read_graph()
        action = next((
            item for item in project_actions(graph, assignments, None)
            if item["node_id"] == node_id and item["executor"] == "AGENT_VERBAL"
            and item["status"] == "READY"
        ), None)
        if action is None:
            raise ConflictError("Choose a scoped verbal Action before recording a note.")
        node = next(node for node in graph["nodes"] if node["id"] == node_id)
        item_id = "live-work:" + operation_id
        return self._append_outline(node, graph["graph_version"], revision,
                                    [{"id": item_id, "text": text}], "note_id")

    def record_plan(self, node_id: str, revision: int, decision: str, steps: list[str]) -> dict:
        graph = self.graph.request("/api/v2/graph")
        node = next((item for item in graph["nodes"] if item["id"] == node_id), None)
        if (not node or node["work_type"] != "ACTION" or node.get("archived")
                or node["status"] in {"DONE", "CANCELLED", "SUPERSEDED"}):
            raise ConflictError("Choose a current L4 Action to record its plan.")
        content = dumps([decision, steps], ensure_ascii=False).encode()
        plan_id = "live-plan:" + sha256(content).hexdigest()[:32]
        additions = [{"id": plan_id, "text": decision}, *(
            {"id": f"{plan_id}:{index}", "parent_id": plan_id, "text": step}
            for index, step in enumerate(steps, start=1)
        )]
        return self._append_outline(node, graph["graph_version"], revision, additions, "plan_id")

    def _append_outline(
        self, node: dict, current_version: int, revision: int, additions: list[dict], id_key: str,
    ) -> dict:
        items = (node.get("tags") or {}).get("daily_outline") or []
        by_id = {item["id"]: item for item in items}
        item_id = additions[0]["id"]
        node_id = node["id"]
        if any(item["id"] in by_id for item in additions):
            if not all(
                item["id"] in by_id and all(by_id[item["id"]].get(k) == v for k, v in item.items())
                for item in additions
            ):
                raise ConflictError("That outline entry already exists with different content.")
            return {"node_id": node_id, id_key: item_id, "graph_version": current_version}
        if current_version != revision:
            raise ConflictError("The outline changed. Read the current Graph before adding to it.")
        receipt = self.graph.request(
            "/api/v2/daily/tasks/" + quote(node_id, safe="") + "/outline",
            {"expected_graph_version": revision, "items": [*items, *additions]},
            method="PUT",
        )
        return {"node_id": node_id, id_key: item_id, "graph_version": receipt["graph_version"]}

    def dispatch(
        self, assignment_id: str, *, auth: tuple[str, str] | None = None,
    ) -> dict:
        path = "/api/v2/assignments/" + quote(assignment_id, safe="")
        detail = self.graph.request(path)
        assignment = detail["assignment"]
        if assignment["state"] == "QUEUED" or not assignment.get("uuma_task_id"):
            graph, assignments = self._read_graph()
            if not any(
                action["assignment_id"] == assignment_id and action["status"] == "READY"
                for action in project_actions(graph, assignments, None)
            ):
                raise ConflictError("The approved assignment needs a ready, scoped Action.")
            prepared = self.bridge.prepare(assignment_id, include_scope=True)
            assignment = prepared["assignment"]
        if assignment["state"] not in {"ASSIGNED", "RUNNING"} or detail.get("blocked_by"):
            raise ConflictError("The assignment is no longer ready for background execution.")
        task = self.control.require_task(assignment["uuma_task_id"])
        run_id = RUN_PREFIX + sha256(task["task_id"].encode()).hexdigest()[:32]
        if task.get("current_run_id") not in {None, run_id}:
            raise ConflictError("This assignment already has a different authorized Run.")
        if not task.get("current_run_id"):
            try:
                self.control.register_run(RunRegistration(
                    run_id=run_id,
                    task_id=task["task_id"],
                    agent_id=assignment["executor_id"],
                    execution_class=task["contract"]["execution_class"],
                    source="orchestrator",
                    initial_status="PENDING",
                ), actor_id="orchestrator")
            except ConflictError:
                if self.control.require_task(task["task_id"]).get("current_run_id") != run_id:
                    raise
        run = self.control.require_run(run_id)
        if run["status"] != "PENDING":
            current = self.bridge.sync(assignment_id)["assignment"]
            return {
                "assignment_id": assignment_id, "state": current["state"], "run_id": run_id,
                "run_status": run["status"],
            }
        current = self.bridge.sync(assignment_id)["assignment"]
        if current["state"] != "RUNNING" or current["uuma_run_id"] != run_id:
            raise ConflictError("Graph did not bind the authorized Run.")
        agent_id = quote(run["agent_id"], safe="")
        if isinstance(self.control, ControlClient):
            binding = self.control.request("GET", f"/registry/agents/{agent_id}/endpoint")
        else:
            binding = RuntimeRegistry(self.control).get(run["agent_id"])
        try:
            accepted = send_run(binding, run, auth=auth)
        except (OSError, RuntimeError) as exc:
            raise ConflictError(
                f"Dispatch receipt for {run_id} is unconfirmed. Reconcile the original Run."
            ) from exc
        dispatch_status = accepted.get("task", {}).get("status", {}).get("state")
        if dispatch_status not in {
            "TASK_STATE_SUBMITTED", "TASK_STATE_WORKING", "TASK_STATE_COMPLETED",
        }:
            raise ConflictError(
                f"Dispatch {run_id} requires reconciliation (transport state: {dispatch_status})."
            )
        return {
            "assignment_id": assignment_id, "state": "WAITING_ASYNC", "run_id": run_id,
            "dispatch": dispatch_status,
            "focus_released": self._release_focus(assignment["node_id"]),
        }
