"""Run the Live Work handoff against real Graph and control ledgers."""

from contextlib import ExitStack
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Event
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from uuma import a2a_client, live_work, live_work_review
from uuma.a2a_node import create_app as node_app
from uuma.api import create_app as control_app
from uuma.auth import TokenRegistry
from uuma.live_work import LiveWorkLoop
from uuma.models import AgentDefinition, ResultContract
from uuma.node_journal import NodeJournal
from uuma.service import ConflictError
from uuma.settings import Settings


def test_voice_dispatch_yields_to_daily_and_result_can_be_reviewed_after_reconnect(
    tmp_path, monkeypatch, capsys,
):
    graph_root = Path(__file__).resolve().parents[2] / "yonc-graph"
    if not (graph_root / "graph_app" / "daily.py").is_file():
        pytest.skip("The corresponding Yonc Graph checkout is required")
    pytest.importorskip("sqlalchemy")
    monkeypatch.syspath_prepend(str(graph_root))
    from graph_app.api import create_app

    monkeypatch.setenv("YONC_USER_REVIEW_TOKEN", "human-test")
    monkeypatch.setenv("YONC_ORCHESTRATOR_TOKEN", "control-test")
    monkeypatch.setenv("YONC_AGENT_COMMIT_TOKEN", "planner-test")
    monkeypatch.setattr("graph_app.frontend_builder.build_frontend", lambda **_: True)
    monkeypatch.setattr("graph_app.frontend_builder.start_frontend_watcher", lambda: None)
    graph_app = create_app(tmp_path / "graph.db")
    settings = Settings(
        data_dir=tmp_path, database_path=tmp_path / "uuma.db",
        artifact_dir=tmp_path / "artifacts", ingest_spool_dir=tmp_path / "spool",
        hermes_executable=tmp_path / "unused-hermes.exe",
    )
    app = control_app(settings)
    control = app.state.control_plane
    control.register_agent(AgentDefinition(
        agent_id="fixture", display_name="Fixture", description="Fixture worker",
        capabilities={"write_report"},
    ), actor_id="system")

    with TestClient(graph_app) as graph, TestClient(app) as api, ExitStack() as fixtures:
        delivery_written = Event()

        def post(path, payload, token=None):
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            response = graph.post(path, json=payload, headers=headers)
            assert response.is_success, response.text
            return response.json()

        class GraphClient:
            def __init__(self, token="control-test"):
                self.token = token

            def request(self, path, payload=None, *, method=None):
                response = graph.request(
                    method or ("POST" if payload is not None else "GET"),
                    path, json=payload, headers={"Authorization": f"Bearer {self.token}"},
                )
                assert response.is_success, response.text
                if payload is not None and path.endswith("/deliveries"):
                    delivery_written.set()
                return response.json()

        def add_action(title, **updates):
            return post("/api/v2/nodes", {
                "title": title, "work_type": "ACTION", "description": title,
                "start_cue": "Open equipment list", "done_when": "User checks result",
                **updates,
            })["node"]["id"]

        def graph_version():
            return graph.get("/api/v2/health").json()["graph_version"]

        project_a = post("/api/v2/nodes", {"title": "Project A", "work_type": "GOAL"})["node"]["id"]
        project_b = post("/api/v2/nodes", {"title": "Project B", "work_type": "GOAL"})["node"]["id"]
        line_a = add_action("Review equipment", parent_id=project_a)
        line_b = add_action("Print labels", parent_id=project_b)
        blocked = add_action("Use reviewed equipment", parent_id=project_b, deadline="2026-12-01")
        post("/api/v2/edges", {
            "source_id": blocked, "target_id": line_a, "relation": "depends_on",
        })
        receipt = post(f"/api/v2/nodes/{line_a}/assignments", {
            "executor_id": "fixture",
            "task_contract": {"objective": "Review equipment", "required_capabilities": ["write_report"]},
            "operation_id": str(uuid4()), "expected_graph_version": graph_version(),
        }, "planner-test")
        assignment = receipt["assignment"]
        path = f"/api/v2/assignments/{assignment['id']}"
        post(path + "/approve", {
            "operation_id": str(uuid4()), "expected_revision": assignment["revision"],
            "expected_graph_version": graph_version(),
        }, "human-test")

        monkeypatch.setattr(live_work.YoncAssignmentClient, "from_env", lambda: GraphClient())
        endpoint = "http://127.0.0.1:8768/agents/fixture"
        monkeypatch.setattr(live_work.RuntimeRegistry, "get", lambda *args: {"endpoint": endpoint})
        remote_invocations = []
        worker_starts = []

        class Worker:
            async def start(self, key, task):
                assert "Approved YONC Action scope:" in task["contract"]["objective"]
                assert "User checks result" in task["contract"]["objective"]
                worker_starts.append((key, task["run_id"]))
                return "runtime-fixture"

            async def get(self, reference):
                assert reference == "runtime-fixture"
                state = control.list_runs()[0]["status"]
                return {"status": "completed" if state in {"REVIEW", "COMPLETED"} else "running"}

        token_registry = TokenRegistry(settings.token_file())
        tokens = token_registry.initialize()
        worker_api = fixtures.enter_context(TestClient(node_app(
            control, NodeJournal(tmp_path / "worker-receipts.db"), token_registry,
            {"fixture": {"adapter": Worker(), "endpoint": endpoint}},
        )))

        def call(binding, method, params, request_id, *, auth):
            assert binding["endpoint"] == endpoint
            assert auth == ("orchestrator", tokens["orchestrator"])
            remote_invocations.append(request_id)
            response = worker_api.post(
                "/agents/fixture/rpc",
                headers={"Authorization": f"Bearer {auth[1]}", "X-Uuma-Identity": auth[0],
                         "A2A-Version": "1.0"},
                json={"jsonrpc": "2.0", "id": request_id, "method": method, "params": params},
            )
            assert response.is_success and "error" not in response.json(), response.text
            return response.json()["result"]

        monkeypatch.setattr(a2a_client, "call", call)
        headers = {
            "Authorization": f"Bearer {tokens['orchestrator']}", "X-Uuma-Identity": "orchestrator",
        }
        voice_token = tmp_path / "livechat.token"
        voice_token.write_text("scoped-voice-test")
        orchestrator_token = tmp_path / "orchestrator.token"
        orchestrator_token.write_text(tokens["orchestrator"])
        monkeypatch.setenv("UUMA_LIVECHAT_TOKEN_FILE", str(voice_token))
        monkeypatch.setenv("UUMA_AGENT_ID", "orchestrator")
        monkeypatch.setenv("UUMA_IDENTITY_TOKEN_FILE", str(orchestrator_token))
        voice = {"Authorization": "Bearer scoped-voice-test", "X-Uuma-Identity": "livechat-yonc"}
        assert api.get("/control/live-work", headers=voice).status_code == 403
        assert api.get("/control/runs", headers=voice).status_code == 403
        assert api.post("/control/live-work/plan", headers={
            **voice, "Authorization": "Bearer invalid",
        }, json={}).status_code == 403
        assert api.get("/control/live-work").status_code == 401
        view = api.get("/control/live-work", headers=headers).json()
        start = api.post("/control/live-work/focus", headers=headers, json={
            "node_id": line_a, "expected_revision": view["focus_revision"],
        })
        assert start.is_success, start.text
        dispatch = f"/control/live-work/assignments/{assignment['id']}/dispatch"
        response = api.post(dispatch, headers=voice)
        assert response.is_success, response.text
        run_id = response.json()["run_id"]
        assert api.post(dispatch, headers=headers).json()["run_id"] == run_id
        assert len(set(remote_invocations)) == 1
        assert len(worker_starts) == 1
        assert len(control.list_runs()) == 1

        # A new client sees the same background run. Daily changes the same focus voice reads.
        view = LiveWorkLoop(control, GraphClient()).snapshot()
        assert view["active"] is None
        assert [item["node_id"] for item in view["waiting"] if item["status"] == "WAITING_ASYNC"] == [
            line_a
        ]
        assert view["next"]["node_id"] == line_b
        assert view["next"]["project_id"] == project_b
        post("/api/v2/daily/activity", {
            "expected_revision": view["focus_revision"], "kind": "task", "node_id": line_b,
        })
        with pytest.raises(ConflictError, match="Daily focus changed"):
            LiveWorkLoop(control, GraphClient()).focus(blocked, view["focus_revision"])

        current = control.require_run(run_id)
        control.submit_result(ResultContract(
            task_id=current["task_id"], run_id=run_id, agent_id="fixture",
            outcome="COMPLETED", summary="Equipment reviewed",
            artifact_refs=["docs://equipment/v1"], structured_rationale=["Checked source list"],
        ), actor_id="fixture")
        # Start a control service relay with no Live Work client request.
        monkeypatch.setenv("UUMA_LIVE_WORK_RELAY", "1")
        with TestClient(app):
            assert delivery_written.wait(8)
        monkeypatch.delenv("UUMA_LIVE_WORK_RELAY")
        view = api.get("/control/live-work", headers=headers).json()
        assert view["active"]["node_id"] == line_b
        assert [item["node_id"] for item in view["reviews"]] == [line_a]
        assert control.require_run(run_id)["status"] == "REVIEW"
        assert graph.get(f"/api/v2/nodes/{line_a}").json()["status"] != "DONE"
        detail = graph.get(path).json()
        delivery = detail["deliveries"][0]
        token_file = tmp_path / "human-review-token"
        token_file.write_text("human-test", encoding="utf-8")
        monkeypatch.setenv("YONC_USER_REVIEW_TOKEN_FILE", str(token_file))
        monkeypatch.setattr(live_work_review, "YoncAssignmentClient",
                            lambda _url, token: GraphClient(token))
        monkeypatch.setattr("sys.argv", [
            "live_work_review", assignment["id"], "--decision", "accept",
            "--delivery-id", delivery["id"], "--result-digest", delivery["result_digest"],
            "--note", "I checked the equipment list.", "--operation-id", str(uuid4()),
        ])
        live_work_review.main()
        first_receipt = capsys.readouterr().out
        live_work_review.main()
        assert capsys.readouterr().out == first_receipt
        assert api.get("/control/live-work", headers=headers).json()["reviews"] == []
        assert control.require_run(run_id)["status"] == "COMPLETED"
        assert graph.get(f"/api/v2/nodes/{line_a}").json()["status"] == "DONE"

        unclear = add_action("Check serial numbers", parent_id=project_b, description="")
        draft_plan = api.post("/control/live-work/plan", headers=voice, json={
            "node_id": unclear, "expected_graph_version": graph_version(),
            "decision": "Identify the selected devices first.", "steps": ["List the devices"],
        })
        assert draft_plan.is_success, draft_plan.text
        response = api.post("/control/live-work/scope", headers=voice, json={
            "node_id": unclear, "expected_graph_version": graph_version(),
            "description": "Check the serial numbers of the three selected devices.",
            "start_cue": "Pick up the first label", "done_when": "All three are recorded",
        })
        assert response.is_success, response.text
        assert graph.get(f"/api/v2/nodes/{unclear}").json()["start_cue"] == "Pick up the first label"

        wake = datetime.now(UTC) + timedelta(minutes=2)
        wait_request = {
            "node_id": line_b, "expected_graph_version": graph_version(),
            "operation_id": str(uuid4()), "note": "Labels are in the printer queue",
            "wait_until": wake.isoformat(),
        }
        wait = api.post("/control/live-work/physical-wait", headers=headers, json=wait_request)
        assert wait.is_success, wait.text
        assert api.post(
            "/control/live-work/physical-wait", headers=headers, json=wait_request,
        ).json() == wait.json()
        snapshot = api.get("/control/live-work", headers=headers).json()
        assert snapshot["active"] is None
        assert snapshot["check_waits"] == []
        assert snapshot["next"]["node_id"] != line_b

        class Later(datetime):
            @classmethod
            def now(cls, tz=None):
                return wake + timedelta(minutes=1)

        monkeypatch.setattr(live_work, "datetime", Later)
        snapshot = api.get("/control/live-work", headers=headers).json()
        assert [item["node_id"] for item in snapshot["check_waits"]] == [line_b]
        assert graph.get(f"/api/v2/nodes/{line_b}").json()["status"] == "BLOCKED"
        completion = {
            "node_id": line_b, "expected_graph_version": graph_version(),
            "operation_id": str(uuid4()), "note": "I checked and collected all printed labels.",
        }
        done = api.post("/control/live-work/complete", headers=headers, json=completion)
        assert done.is_success, done.text
        assert done.json()["status"] == "DONE"
        assert api.post(
            "/control/live-work/complete", headers=headers, json=completion,
        ).json() == done.json()

        verbal = add_action("Record pickup time", tags={"live_executor": "AGENT_VERBAL"})
        note_request = {
            "node_id": verbal, "expected_graph_version": graph_version(),
            "operation_id": str(uuid4()), "text": "The labels were collected at 15:00.",
        }
        note = api.post("/control/live-work/note", headers=headers, json=note_request)
        assert note.is_success, note.text
        assert api.post(
            "/control/live-work/note", headers=headers, json=note_request,
        ).json() == note.json()
        outline = graph.get(f"/api/v2/nodes/{verbal}").json()["tags"]["daily_outline"]
        assert len(outline) == 1 and outline[0]["text"] == note_request["text"]

        plan_request = {
            "node_id": verbal, "expected_graph_version": graph_version(),
            "decision": "Record the time against the office clock.",
            "steps": ["Read the timestamp", "Enter it in the pickup log"],
        }
        plan = api.post("/control/live-work/plan", headers=headers, json=plan_request)
        assert plan.is_success, plan.text
        assert api.post(
            "/control/live-work/plan", headers=headers, json=plan_request,
        ).json() == plan.json()
        saved = graph.get(f"/api/v2/nodes/{verbal}").json()["tags"]["daily_outline"]
        assert saved[0] == outline[0]
        assert [item["text"] for item in saved[1:]] == [
            plan_request["decision"], *plan_request["steps"],
        ]
        assert all(item["parent_id"] == plan.json()["plan_id"] for item in saved[2:])
        stale = api.post("/control/live-work/plan", headers=headers, json={
            **plan_request, "decision": "A different decision",
        })
        assert stale.status_code == 409
