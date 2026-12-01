"""Authenticated entry point for the Orchestrator's Live Work tools."""

from __future__ import annotations

import asyncio
import logging
import os
from contextlib import asynccontextmanager, suppress
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from .live_work import LiveWorkLoop
from .service import ControlPlane, ControlPlaneError
from .yonc_assignments import YoncAssignmentClient

logger = logging.getLogger(__name__)


class FocusRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    node_id: str = Field(min_length=1, max_length=200)
    expected_revision: int = Field(ge=1)


class ScopeRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    node_id: str = Field(min_length=1, max_length=200)
    expected_graph_version: int = Field(ge=1)
    description: str = Field(min_length=1, max_length=8000)
    start_cue: str = Field(min_length=1, max_length=2000)
    done_when: str = Field(min_length=1, max_length=4000)
    inputs: list[str] | None = Field(default=None, max_length=100)


class ActionDecisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    node_id: str = Field(min_length=1, max_length=200)
    expected_graph_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=36)
    note: str = Field(min_length=1, max_length=2000)


class WaitRequest(ActionDecisionRequest):
    wait_until: AwareDatetime | None = None


class NoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    node_id: str = Field(min_length=1, max_length=200)
    expected_graph_version: int = Field(ge=1)
    operation_id: str = Field(min_length=1, max_length=36)
    text: str = Field(min_length=1, max_length=5000)


class PlanRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    node_id: str = Field(min_length=1, max_length=200)
    expected_graph_version: int = Field(ge=1)
    decision: str = Field(min_length=1, max_length=5000)
    steps: list[Annotated[str, StringConstraints(strip_whitespace=True, min_length=1,
                                                 max_length=5000)]] = Field(max_length=30)


def live_work_router(control: ControlPlane, control_auth) -> APIRouter:
    def loop() -> LiveWorkLoop:
        try:
            graph = YoncAssignmentClient.from_env()
        except ValueError as exc:
            raise HTTPException(status_code=503, detail="Live Work Graph is not configured.") from exc
        return LiveWorkLoop(control, graph)

    async def relay():
        previous_issue = None
        while True:
            try:
                conflicts = await asyncio.to_thread(loop().reconcile)
                issue = f"{len(conflicts)} assignments could not be reconciled" if conflicts else None
            except (ControlPlaneError, HTTPException, OSError, ValueError) as exc:
                issue = type(exc).__name__
            if issue and issue != previous_issue:
                logger.warning("Live Work relay: %s", issue)
            previous_issue = issue
            await asyncio.sleep(5)

    @asynccontextmanager
    async def lifespan(_app):
        if os.getenv("UUMA_LIVE_WORK_RELAY") != "1":
            yield
            return
        task = asyncio.create_task(relay())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    router = APIRouter(
        prefix="/control/live-work", dependencies=[Depends(control_auth)], lifespan=lifespan,
    )

    @router.get("")
    def snapshot(
        mode: Literal["VOICE_ONLY", "AT_DESK", "ON_SITE", "ANY"] = "AT_DESK",
        project_id: str | None = None,
    ):
        return loop().snapshot(mode, project_id)

    @router.post("/focus")
    def focus(body: FocusRequest):
        return loop().focus(body.node_id, body.expected_revision)

    @router.post("/scope")
    def scope(body: ScopeRequest):
        return loop().save_scope(
            body.node_id, body.expected_graph_version,
            body.model_dump(exclude={"node_id", "expected_graph_version"}, exclude_none=True),
        )

    @router.post("/physical-wait")
    def wait(body: WaitRequest):
        try:
            return loop().physical_wait(
                body.node_id, body.expected_graph_version, body.operation_id,
                body.note, body.wait_until,
            )
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc

    @router.post("/note")
    def note(body: NoteRequest):
        return loop().record_note(
            body.node_id, body.expected_graph_version, body.operation_id, body.text,
        )

    @router.post("/plan")
    def plan(body: PlanRequest):
        return loop().record_plan(
            body.node_id, body.expected_graph_version, body.decision, body.steps,
        )

    @router.post("/complete")
    def complete(body: ActionDecisionRequest):
        return loop().complete(
            body.node_id, body.expected_graph_version, body.operation_id, body.note,
        )

    @router.post("/assignments/{assignment_id}/dispatch")
    def dispatch(
        assignment_id: str,
        identity: str = Depends(control_auth),
        authorization: str = Header(),
    ):
        return loop().dispatch(assignment_id, auth=(identity, authorization[7:].strip()))

    return router
