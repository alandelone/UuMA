from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote, urlencode

from mcp.server.fastmcp import FastMCP

from .brainstormer_client import BrainstormerClient
from .brainstormer_state import BrainstormerStore
from .control_client import ControlClient, control_backend
from .diagnostics import (
    DiagnosticBackend,
    DiagnosticEngine,
    DiagnosticSettings,
    IncidentContext,
    RemediationStatus,
)
from .models import GraphOperation, RunRegistration, TaskContract, VerificationDecision
from .service import ControlPlane

mcp = FastMCP("uuma-control")


@lru_cache(maxsize=1)
def _brainstormer_store() -> BrainstormerStore | BrainstormerClient:
    if os.environ.get("UUMA_BRAINSTORMER_MCP_URL"):
        return BrainstormerClient.from_env()
    return BrainstormerStore.from_env()


@lru_cache(maxsize=1)
def _control_plane() -> ControlPlane | ControlClient:
    return control_backend()


def _assert_orchestrator() -> None:
    if os.environ.get("UUMA_AGENT_ID", "").strip() != "orchestrator":
        raise PermissionError("The Control MCP is restricted to the Orchestrator profile.")


@mcp.tool()
def live_work_next(mode: str = "AT_DESK", project_id: str = "") -> dict[str, Any]:
    """Read Yonc's current focus, the next Action, waiting lines and deliveries to review."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .yonc_assignments import YoncAssignmentClient

    control = _control_plane()
    if isinstance(control, ControlClient):
        query = urlencode({"mode": mode, **({"project_id": project_id} if project_id else {})})
        return control.request("GET", "/control/live-work?" + query)
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).snapshot(mode, project_id or None)


@mcp.tool()
def live_work_focus(node_id: str, expected_revision: int) -> dict[str, Any]:
    """Start the user's chosen ready Action as the sole Daily focus at the displayed revision."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .yonc_assignments import YoncAssignmentClient

    control = _control_plane()
    if isinstance(control, ControlClient):
        return control.request("POST", "/control/live-work/focus", {
            "node_id": node_id, "expected_revision": expected_revision,
        })
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).focus(node_id, expected_revision)


@mcp.tool()
def live_work_dispatch(assignment_id: str) -> dict[str, Any]:
    """Start one existing human-approved Yonc allocation on a durable UuMA Run, then return."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .yonc_assignments import YoncAssignmentClient

    control = _control_plane()
    if isinstance(control, ControlClient):
        key = quote(assignment_id, safe="")
        return control.request("POST", f"/control/live-work/assignments/{key}/dispatch")
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).dispatch(assignment_id)


@mcp.tool()
def live_work_save_scope(
    node_id: str, expected_graph_version: int, description: str, start_cue: str,
    done_when: str, inputs: list[str] | None = None,
) -> dict[str, Any]:
    """Save scope for an unassigned Action after the user explicitly confirms the exact wording."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .live_work_api import ScopeRequest
    from .yonc_assignments import YoncAssignmentClient

    body = ScopeRequest(
        node_id=node_id, expected_graph_version=expected_graph_version,
        description=description, start_cue=start_cue, done_when=done_when, inputs=inputs,
    )
    control = _control_plane()
    if isinstance(control, ControlClient):
        return control.request("POST", "/control/live-work/scope", body.model_dump(mode="json"))
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).save_scope(
        node_id, expected_graph_version,
        body.model_dump(exclude={"node_id", "expected_graph_version"}, exclude_none=True),
    )


@mcp.tool()
def live_work_physical_wait(
    node_id: str, expected_graph_version: int, operation_id: str, note: str,
    wait_until: str | None = None,
) -> dict[str, Any]:
    """Park a human Action until an ISO time, or clear its wait after the user checks it."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .live_work_api import WaitRequest
    from .yonc_assignments import YoncAssignmentClient

    body = WaitRequest.model_validate({
        "node_id": node_id, "expected_graph_version": expected_graph_version,
        "operation_id": operation_id, "note": note, "wait_until": wait_until,
    })
    control = _control_plane()
    if isinstance(control, ControlClient):
        return control.request("POST", "/control/live-work/physical-wait",
                               body.model_dump(mode="json"))
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).physical_wait(
        node_id, expected_graph_version, operation_id, note, body.wait_until,
    )


@mcp.tool()
def live_work_record_note(
    node_id: str, expected_graph_version: int, operation_id: str, text: str,
) -> dict[str, Any]:
    """Append the user's confirmed wording to a scoped verbal Action's Daily notes."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .live_work_api import NoteRequest
    from .yonc_assignments import YoncAssignmentClient

    body = NoteRequest(
        node_id=node_id, expected_graph_version=expected_graph_version,
        operation_id=operation_id, text=text,
    )
    control = _control_plane()
    if isinstance(control, ControlClient):
        return control.request("POST", "/control/live-work/note", body.model_dump(mode="json"))
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).record_note(
        node_id, expected_graph_version, operation_id, body.text,
    )


@mcp.tool()
def live_work_complete(
    node_id: str, expected_graph_version: int, operation_id: str, note: str,
) -> dict[str, Any]:
    """Record an explicit user completion report for a scoped human or verbal Action."""
    _assert_orchestrator()
    from .live_work import LiveWorkLoop
    from .live_work_api import ActionDecisionRequest
    from .yonc_assignments import YoncAssignmentClient

    body = ActionDecisionRequest(
        node_id=node_id, expected_graph_version=expected_graph_version,
        operation_id=operation_id, note=note,
    )
    control = _control_plane()
    if isinstance(control, ControlClient):
        return control.request("POST", "/control/live-work/complete", body.model_dump(mode="json"))
    return LiveWorkLoop(control, YoncAssignmentClient.from_env()).complete(
        body.node_id, body.expected_graph_version, body.operation_id, body.note,
    )


@mcp.tool()
def create_task(contract_json: str) -> dict[str, Any]:
    """Create a task from a validated TaskContract JSON document."""
    _assert_orchestrator()
    contract = TaskContract.model_validate_json(contract_json)
    return _control_plane().create_task(contract, actor_id="orchestrator").model_dump(mode="json")


@mcp.tool()
def route_task(task_id: str) -> dict[str, Any]:
    """Filter Agents by capability, permission, dependencies, and workload."""
    _assert_orchestrator()
    return _control_plane().route_task(task_id).model_dump(mode="json")


@mcp.tool()
def assign_task(task_id: str, agent_id: str, user_approved: bool = False) -> dict[str, str]:
    """Assign an approved task to an authorized Agent."""
    _assert_orchestrator()
    _control_plane().assign_task(task_id, agent_id, user_approved=user_approved)
    return {"task_id": task_id, "agent_id": agent_id, "status": "READY"}


@mcp.tool()
def prepare_yonc_assignment(assignment_id: str) -> dict[str, Any]:
    """Create, route and assign an accepted Graph Action; does not start execution."""
    _assert_orchestrator()
    from .yonc_assignments import YoncAssignmentBridge, YoncAssignmentClient
    return YoncAssignmentBridge(_control_plane(), YoncAssignmentClient.from_env()).prepare(
        assignment_id
    )


@mcp.tool()
def sync_yonc_assignment(assignment_id: str) -> dict[str, Any]:
    """Return execution evidence to Graph; all project acceptance remains with the user."""
    _assert_orchestrator()
    from .yonc_assignments import YoncAssignmentBridge, YoncAssignmentClient
    return YoncAssignmentBridge(_control_plane(), YoncAssignmentClient.from_env()).sync(assignment_id)


@mcp.tool()
def propose_graph_operation(operation_json: str) -> dict[str, str]:
    """Propose a version-checked graph mutation; structural changes await user approval."""
    _assert_orchestrator()
    operation = GraphOperation.model_validate_json(operation_json)
    _control_plane().propose_operation(operation, actor_id="orchestrator")
    return {"operation_id": operation.operation_id, "status": "PROPOSED"}


@mcp.tool()
def approve_graph_operation(operation_id: str) -> dict[str, str]:
    """Record explicit user approval and apply a proposed graph operation."""
    _assert_orchestrator()
    _control_plane().approve_operation(operation_id, actor_id="orchestrator")
    return {"operation_id": operation_id, "status": "APPROVED"}


@mcp.tool()
def register_run(registration_json: str, takeover: bool = False) -> dict[str, Any]:
    """Register a new execution attempt; takeover explicitly supersedes an active Run."""
    _assert_orchestrator()
    registration = RunRegistration.model_validate_json(registration_json)
    return (
        _control_plane()
        .register_run(registration, actor_id="orchestrator", takeover=takeover)
        .model_dump(mode="json")
    )


@mcp.tool()
def get_verification_context(run_id: str) -> dict[str, Any]:
    """Read the frozen acceptance and result digests required for independent review."""
    _assert_orchestrator()
    return _control_plane().verification_context(run_id)


@mcp.tool()
def verify_result(decision_json: str) -> dict[str, Any]:
    """Record independent acceptance evidence and complete only an approved current Run."""
    _assert_orchestrator()
    decision = VerificationDecision.model_validate_json(decision_json)
    return _control_plane().verify_result(decision, actor_id="orchestrator").model_dump(
        mode="json"
    )


@mcp.tool()
def review_brainstormer_transaction(
    proposal_id: str, approve: bool, review_note: str
) -> dict[str, Any]:
    """Review a Brainstormer structure or decision transaction at the control boundary."""
    _assert_orchestrator()
    return _brainstormer_store().review(
        proposal_id,
        actor_id="orchestrator",
        approve=approve,
        note=review_note,
    )


@mcp.tool()
def list_runs(status: str = "", agent_id: str = "") -> list[dict[str, Any]]:
    """List current Run projections for monitoring."""
    _assert_orchestrator()
    return _control_plane().list_runs(status=status or None, agent_id=agent_id or None)


@mcp.tool()
def get_run(run_id: str) -> dict[str, Any]:
    """Get one Run projection including progress, blocker, attempt, and result."""
    _assert_orchestrator()
    return _control_plane().require_run(run_id)


@mcp.tool()
def request_cancel(run_id: str) -> dict[str, str]:
    """Record a cancellation request; the Hermes adapter performs the external stop."""
    _assert_orchestrator()
    _control_plane().request_cancel(run_id)
    return {"run_id": run_id, "status": "CANCEL_REQUESTED"}


@mcp.tool()
def system_health() -> dict[str, Any]:
    """Verify the immutable event chain and return projection counts."""
    _assert_orchestrator()
    return _control_plane().health()


@mcp.tool()
def dispatch_run(run_id: str) -> dict[str, Any]:
    """Dispatch an existing assigned Run through its trusted A2A endpoint; never approve or resume."""
    _assert_orchestrator()
    from .a2a_client import send_run
    from .runtime_registry import RuntimeRegistry
    control = _control_plane()
    run = control.require_run(run_id)
    if isinstance(control, ControlClient):
        from urllib.parse import quote
        binding = control.request("GET", f"/registry/agents/{quote(run['agent_id'], safe='')}/endpoint")
    else:
        binding = RuntimeRegistry(control).get(run["agent_id"])
    return send_run(binding, run)


@lru_cache(maxsize=1)
def _diagnostic_engine() -> DiagnosticEngine:
    return DiagnosticEngine(DiagnosticSettings.from_env())


@mcp.tool()
def diagnose_run(
    run_id: str,
    backend: str = "auto",
    working_directory: str = "",
) -> dict[str, Any]:
    """Diagnose a blocked or failed Run using agy -p or codex exec and propose a remediation patch."""
    _assert_orchestrator()
    run = _control_plane().require_run(run_id)
    task = _control_plane().require_task(run["task_id"])
    progress = run.get("progress") or {}
    result = run.get("result") or {}

    error_message = (
        progress.get("blocker")
        or result.get("error")
        or f"Run {run_id} failed with status {run.get('status')}"
    )

    cwd = working_directory or os.environ.get("UUMA_WORKSPACE_ROOT", str(Path.cwd()))
    incident = IncidentContext(
        run_id=run_id,
        task_id=run["task_id"],
        agent_id=run["agent_id"],
        error_message=error_message,
        working_directory=cwd,
        context_files=[],
        recent_logs=[f"Task Title: {task.get('title')}", f"Status: {run.get('status')}"],
    )

    engine = _diagnostic_engine()
    diag_backend = (
        DiagnosticBackend(backend.lower())
        if backend.lower() in {"agy", "codex", "auto"}
        else DiagnosticBackend.AUTO
    )
    report = engine.run_diagnostics(incident, backend=diag_backend)
    proposal = engine.create_proposal(report, incident)

    return {
        "remediation_id": proposal.remediation_id,
        "incident_id": incident.incident_id,
        "run_id": run_id,
        "agent_id": proposal.agent_id,
        "status": proposal.status.value,
        "backend_used": report.backend_used,
        "root_cause": report.root_cause,
        "impact_analysis": report.impact_analysis,
        "remediation_proposal": report.remediation_proposal,
        "unified_diff": report.unified_diff,
        "target_files": proposal.target_files,
        "verification_plan": report.verification_plan,
        "user_confirmation_required": True,
        "requires_user_approval": True,
    }


@mcp.tool()
def get_remediation(remediation_id: str) -> dict[str, Any]:
    """Get the full diagnostic report and remediation proposal by ID."""
    _assert_orchestrator()
    proposal = _diagnostic_engine().get_proposal(remediation_id)
    if proposal is None:
        raise KeyError(f"Unknown remediation proposal: {remediation_id}")
    return proposal.model_dump(mode="json")


@mcp.tool()
def list_remediations(status: str = "", agent_id: str = "") -> list[dict[str, Any]]:
    """List stored remediation proposals filtered by status or agent_id."""
    _assert_orchestrator()
    st = RemediationStatus(status) if status in RemediationStatus.__members__ else None
    proposals = _diagnostic_engine().list_proposals(status=st, agent_id=agent_id or None)
    return [p.model_dump(mode="json") for p in proposals]


@mcp.tool()
def approve_remediation(
    remediation_id: str,
    approve: bool = True,
    note: str = "",
) -> dict[str, Any]:
    """Record explicit user approval or rejection for a remediation proposal."""
    _assert_orchestrator()
    updated = _diagnostic_engine().approve_proposal(remediation_id, approve=approve, note=note)
    return {
        "remediation_id": remediation_id,
        "status": updated.status.value,
        "approved_at": updated.approved_at.isoformat() if updated.approved_at else None,
        "note": note,
    }


@mcp.tool()
def apply_remediation(
    remediation_id: str,
    working_directory: str = "",
) -> dict[str, Any]:
    """Apply an approved remediation patch to the codebase and record execution."""
    _assert_orchestrator()
    cwd = working_directory or os.environ.get("UUMA_WORKSPACE_ROOT", str(Path.cwd()))
    return _diagnostic_engine().apply_remediation(remediation_id, working_directory=cwd)


def main() -> None:
    if os.environ.get("UUMA_REMOTE_MCP_URL"):
        from .remote_mcp import run_stdio_proxy
        run_stdio_proxy("control")
        return
    mcp.run()


if __name__ == "__main__":
    main()
