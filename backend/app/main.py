"""FastAPI backend for HackForge with LangGraph orchestration, SSE streaming, and SQLite persistence."""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, AsyncGenerator

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
try:
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
except ImportError:
    AsyncSqliteSaver = None  # type: ignore[assignment]
from langgraph.checkpoint.memory import MemorySaver
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import get_settings
from app.database import AsyncSessionLocal, get_db, init_db
from app.demo_data import run_showcase_simulation
from app.exporter import render_markdown_dossier
from app.graph import build_validation_graph
from app.models import AgentExecutionLog, ValidationSession
from app.nodes import node_mvp_architect, node_pitch_coach
from app.schemas import (
    AgentLogItem,
    MVPSpec,
    MarketScanReport,
    PitchBlueprint,
    ProblemBrief,
    RerunNodeRequest,
    SessionDetail,
    SessionSummary,
    TeamMemberInput,
    ValidateSessionRequest,
    ValidateSessionResponse,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("hackforge")
settings = get_settings()

limiter = Limiter(key_func=get_remote_address)


# ---------------------------------------------------------------------------
# In-memory SSE Event Hub (replays history + streams live updates)
# ---------------------------------------------------------------------------
@dataclass
class StreamChannel:
    history: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    subscribers: list[asyncio.Queue[tuple[str, dict[str, Any]] | None]] = field(
        default_factory=list
    )
    closed: bool = False


class EventStreamHub:
    """Thread-safe / async-safe pub-sub hub for SSE session streams."""

    def __init__(self) -> None:
        self._channels: dict[str, StreamChannel] = {}

    def create(self, session_id: str) -> StreamChannel:
        ch = StreamChannel()
        self._channels[session_id] = ch
        return ch

    async def publish(self, session_id: str, event: str, data: dict[str, Any]) -> None:
        ch = self._channels.get(session_id)
        if not ch:
            return
        item = (event, data)
        ch.history.append(item)
        for q in list(ch.subscribers):
            await q.put(item)

    async def close(self, session_id: str) -> None:
        ch = self._channels.get(session_id)
        if not ch:
            return
        ch.closed = True
        for q in list(ch.subscribers):
            await q.put(None)

    def get(self, session_id: str) -> StreamChannel | None:
        return self._channels.get(session_id)


event_hub = EventStreamHub()


@asynccontextmanager
async def lifespan(_: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    lifespan=lifespan,
)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Serialization Helpers
# ---------------------------------------------------------------------------
def _to_session_detail(row: ValidationSession) -> SessionDetail:
    members = [TeamMemberInput(**m) for m in json.loads(row.team_members_json)]
    logs = [
        AgentLogItem(
            node_name=log.node_name,
            attempt_number=log.attempt_number,
            started_at=log.started_at,
            completed_at=log.completed_at,
            latency_ms=log.latency_ms,
            model_used=log.model_used,
            input_tokens=log.input_tokens,
            output_tokens=log.output_tokens,
            status=log.status,
            error_detail=log.error_detail,
        )
        for log in (row.logs or [])
    ]
    return SessionDetail(
        id=row.id,
        created_at=row.created_at,
        updated_at=row.updated_at,
        title=row.title,
        problem_statement=row.problem_statement,
        duration_hours=row.duration_hours,
        team_members=members,
        custom_constraints=row.custom_constraints,
        status=row.status,
        pivot_count=row.pivot_count,
        novelty_score=row.novelty_score,
        problem_brief=ProblemBrief(**json.loads(row.problem_brief_json))
        if row.problem_brief_json
        else None,
        market_report=MarketScanReport(**json.loads(row.market_report_json))
        if row.market_report_json
        else None,
        mvp_spec=MVPSpec(**json.loads(row.mvp_spec_json))
        if row.mvp_spec_json
        else None,
        pitch_blueprint=PitchBlueprint(**json.loads(row.pitch_blueprint_json))
        if row.pitch_blueprint_json
        else None,
        total_tokens_used=row.total_tokens_used,
        execution_time_ms=row.execution_time_ms,
        error_message=row.error_message,
        logs=logs,
    )


async def _record_node_log(session_id: str, payload: dict[str, Any]) -> None:
    started_str = payload.get("started_at")
    started_dt = (
        datetime.fromisoformat(started_str)
        if started_str
        else datetime.now(timezone.utc)
    )
    async with AsyncSessionLocal() as db:
        log_row = AgentExecutionLog(
            session_id=session_id,
            node_name=payload["node"],
            attempt_number=payload.get("attempt", 1),
            started_at=started_dt,
            completed_at=datetime.now(timezone.utc),
            latency_ms=payload.get("latency_ms", 0),
            model_used=payload.get("model"),
            input_tokens=payload.get("input_tokens", 0),
            output_tokens=payload.get("output_tokens", 0),
            status="SUCCESS",
        )
        db.add(log_row)
        await db.commit()


# ---------------------------------------------------------------------------
# Background Pipeline Executor
# ---------------------------------------------------------------------------
async def _execute_pipeline(session_id: str, req: ValidateSessionRequest) -> None:
    t0 = time.perf_counter()

    async def emitter(event: str, payload: dict[str, Any]) -> None:
        await event_hub.publish(session_id, event, payload)
        if event == "node_completed":
            await _record_node_log(session_id, payload)

    try:
        team_dicts = [m.model_dump() for m in req.team_members]

        if req.execution_mode == "demo":
            final_state = await run_showcase_simulation(
                problem_statement=req.problem_statement,
                duration_hours=req.duration_hours,
                team_members=team_dicts,
                emitter=emitter,
            )
        else:
            initial_state = {
                "session_id": session_id,
                "problem_statement": req.problem_statement,
                "hackathon_duration_hours": req.hackathon_duration_hours
                if hasattr(req, "hackathon_duration_hours")
                else req.duration_hours,
                "team_members": team_dicts,
                "custom_constraints": req.custom_constraints,
                "pivot_count": 0,
                "rejected_angles": [],
                "total_tokens_used": 0,
            }
            run_config = {
                "configurable": {
                    "thread_id": session_id,
                    "google_api_key": (req.google_api_key_override or "").strip()
                    or settings.google_api_key,
                    "tavily_api_key": (req.tavily_api_key_override or "").strip()
                    or settings.tavily_api_key,
                    "emitter": emitter,
                }
            }
            if AsyncSqliteSaver is not None:
                async with AsyncSqliteSaver.from_conn_string(
                    settings.checkpoint_db_path
                ) as checkpointer:
                    graph = build_validation_graph(checkpointer=checkpointer)
                    final_state = await graph.ainvoke(initial_state, config=run_config)
            else:
                logger.warning(
                    "langgraph-checkpoint-sqlite not installed; using in-memory checkpointer."
                )
                graph = build_validation_graph(checkpointer=MemorySaver())
                final_state = await graph.ainvoke(initial_state, config=run_config)

        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        pb = final_state.get("problem_brief")
        mr = final_state.get("market_report")
        mvp = final_state.get("mvp_spec")
        pitch = final_state.get("pitch_blueprint")

        async with AsyncSessionLocal() as db:
            row = await db.get(ValidationSession, session_id)
            if row:
                row.status = "COMPLETED"
                row.title = pb["selected_angle"]["title"] if pb else "Validated Blueprint"
                row.pivot_count = final_state.get("pivot_count", 0)
                row.novelty_score = mr.get("novelty_score") if mr else None
                row.problem_brief_json = json.dumps(pb) if pb else None
                row.market_report_json = json.dumps(mr) if mr else None
                row.mvp_spec_json = json.dumps(mvp) if mvp else None
                row.pitch_blueprint_json = json.dumps(pitch) if pitch else None
                row.total_tokens_used = final_state.get("total_tokens_used", 0)
                row.execution_time_ms = elapsed_ms
                await db.commit()

        await event_hub.publish(
            session_id,
            "pipeline_completed",
            {
                "session_id": session_id,
                "execution_time_ms": elapsed_ms,
                "novelty_score": mr.get("novelty_score") if mr else None,
                "pivot_count": final_state.get("pivot_count", 0),
            },
        )
    except Exception as exc:
        logger.exception("Validation pipeline failed for session %s", session_id)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)
        async with AsyncSessionLocal() as db:
            row = await db.get(ValidationSession, session_id)
            if row:
                row.status = "FAILED"
                row.error_message = str(exc)
                row.execution_time_ms = elapsed_ms
                await db.commit()
        await event_hub.publish(
            session_id,
            "pipeline_failed",
            {"session_id": session_id, "error": str(exc)},
        )
    finally:
        await event_hub.close(session_id)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
async def healthcheck() -> dict[str, Any]:
    """Check service liveness and server-side provider key availability."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "has_google_key": bool(settings.google_api_key.strip()),
        "has_tavily_key": bool(settings.tavily_api_key.strip()),
    }


@app.post(
    "/api/v1/sessions/validate",
    response_model=ValidateSessionResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
@limiter.limit(settings.rate_limit_validate)
async def start_validation(
    request: Request,
    payload: ValidateSessionRequest,
    db: AsyncSession = Depends(get_db),
) -> ValidateSessionResponse:
    """Create a validation session and launch the LangGraph pipeline asynchronously."""
    if payload.execution_mode == "autonomous":
        has_key = bool(
            (payload.google_api_key_override or "").strip()
            or settings.google_api_key.strip()
        )
        if not has_key:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    "GOOGLE_API_KEY is missing. Set it in .env, paste a Gemini key in Studio Settings, "
                    "or run with Showcase Simulation Mode."
                ),
            )

    session_id = str(uuid.uuid4())
    row = ValidationSession(
        id=session_id,
        problem_statement=payload.problem_statement,
        duration_hours=payload.duration_hours,
        team_members_json=json.dumps([m.model_dump() for m in payload.team_members]),
        custom_constraints=payload.custom_constraints,
        status="RUNNING",
    )
    db.add(row)
    await db.commit()

    event_hub.create(session_id)
    asyncio.create_task(_execute_pipeline(session_id, payload))

    return ValidateSessionResponse(
        session_id=session_id,
        status="RUNNING",
        stream_url=f"/api/v1/sessions/{session_id}/stream",
    )


@app.get("/api/v1/sessions/{session_id}/stream")
async def stream_session_events(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> StreamingResponse:
    """Server-Sent Events (SSE) stream for live agent progress updates."""
    ch = event_hub.get(session_id)
    if ch is None:
        row = await db.get(ValidationSession, session_id)
        if not row:
            raise HTTPException(status_code=404, detail="Session not found")

        async def _replay_terminal() -> AsyncGenerator[str, None]:
            if row.status == "COMPLETED":
                payload = json.dumps(
                    {
                        "session_id": row.id,
                        "execution_time_ms": row.execution_time_ms or 0,
                        "novelty_score": row.novelty_score,
                        "pivot_count": row.pivot_count,
                    }
                )
                yield f"event: pipeline_completed\ndata: {payload}\n\n"
            else:
                payload = json.dumps(
                    {"session_id": row.id, "error": row.error_message or "Unknown error"}
                )
                yield f"event: pipeline_failed\ndata: {payload}\n\n"

        return StreamingResponse(_replay_terminal(), media_type="text/event-stream")

    async def _event_generator() -> AsyncGenerator[str, None]:
        queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()
        # Snapshot existing history & register live queue
        existing = list(ch.history)
        if not ch.closed:
            ch.subscribers.append(queue)
        try:
            for ev_name, ev_data in existing:
                yield f"event: {ev_name}\ndata: {json.dumps(ev_data)}\n\n"
                if ev_name in {"pipeline_completed", "pipeline_failed"}:
                    return

            if ch.closed:
                return

            while True:
                item = await queue.get()
                if item is None:
                    break
                ev_name, ev_data = item
                yield f"event: {ev_name}\ndata: {json.dumps(ev_data)}\n\n"
                if ev_name in {"pipeline_completed", "pipeline_failed"}:
                    break
        finally:
            if queue in ch.subscribers:
                ch.subscribers.remove(queue)

    return StreamingResponse(_event_generator(), media_type="text/event-stream")


@app.get("/api/v1/sessions", response_model=list[SessionSummary])
async def list_sessions(
    limit: int = 25,
    db: AsyncSession = Depends(get_db),
) -> list[SessionSummary]:
    """List recent validation sessions for the sidebar history."""
    stmt = (
        select(ValidationSession)
        .order_by(desc(ValidationSession.created_at))
        .limit(min(limit, 100))
    )
    rows = (await db.execute(stmt)).scalars().all()
    return [
        SessionSummary(
            id=r.id,
            title=r.title,
            status=r.status,
            novelty_score=r.novelty_score,
            pivot_count=r.pivot_count,
            duration_hours=r.duration_hours,
            execution_time_ms=r.execution_time_ms,
            created_at=r.created_at,
        )
        for r in rows
    ]


@app.get("/api/v1/sessions/{session_id}", response_model=SessionDetail)
async def get_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> SessionDetail:
    """Retrieve a complete persisted validation blueprint and execution telemetry."""
    stmt = (
        select(ValidationSession)
        .options(selectinload(ValidationSession.logs))
        .where(ValidationSession.id == session_id)
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    return _to_session_detail(row)


@app.delete("/api/v1/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_session(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Delete a validation session."""
    row = await db.get(ValidationSession, session_id)
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    await db.delete(row)
    await db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.post("/api/v1/sessions/{session_id}/rerun-node", response_model=SessionDetail)
async def rerun_node(
    session_id: str,
    payload: RerunNodeRequest,
    db: AsyncSession = Depends(get_db),
) -> SessionDetail:
    """Targeted regeneration of MVP Architect (and Pitch Coach) or Pitch Coach alone."""
    stmt = (
        select(ValidationSession)
        .options(selectinload(ValidationSession.logs))
        .where(ValidationSession.id == session_id)
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")
    if not row.problem_brief_json or not row.market_report_json:
        raise HTTPException(
            status_code=400,
            detail="Session must have completed Problem Brief and Market Scan before rerunning downstream nodes.",
        )

    api_key = (payload.google_api_key_override or "").strip() or settings.google_api_key
    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY is required to regenerate a node.",
        )

    state: dict[str, Any] = {
        "session_id": row.id,
        "problem_statement": row.problem_statement,
        "hackathon_duration_hours": row.duration_hours,
        "team_members": json.loads(row.team_members_json),
        "custom_constraints": row.custom_constraints,
        "override_instruction": payload.override_instruction,
        "problem_brief": json.loads(row.problem_brief_json),
        "market_report": json.loads(row.market_report_json),
        "mvp_spec": json.loads(row.mvp_spec_json) if row.mvp_spec_json else None,
        "total_tokens_used": row.total_tokens_used,
    }

    async def _log_emitter(event: str, ev_payload: dict[str, Any]) -> None:
        if event == "node_completed":
            await _record_node_log(session_id, ev_payload)

    run_config = {
        "configurable": {
            "google_api_key": api_key,
            "emitter": _log_emitter,
        }
    }

    if payload.target_node == "mvp_architect":
        mvp_out = await node_mvp_architect(state, run_config)
        state.update(mvp_out)
        # Keep pitch synchronized with updated MVP spec
        state["override_instruction"] = (
            f"Reflect the updated architecture constraint: {payload.override_instruction}"
        )
        pitch_out = await node_pitch_coach(state, run_config)
        state.update(pitch_out)
        row.mvp_spec_json = json.dumps(state["mvp_spec"])
        row.pitch_blueprint_json = json.dumps(state["pitch_blueprint"])
    else:
        if not state.get("mvp_spec"):
            raise HTTPException(
                status_code=400,
                detail="MVP Spec is required before regenerating Pitch Coach.",
            )
        pitch_out = await node_pitch_coach(state, run_config)
        state.update(pitch_out)
        row.pitch_blueprint_json = json.dumps(state["pitch_blueprint"])

    row.total_tokens_used = state.get("total_tokens_used", row.total_tokens_used)
    await db.commit()

    refreshed = (await db.execute(stmt)).scalar_one()
    return _to_session_detail(refreshed)


@app.get("/api/v1/sessions/{session_id}/export/markdown")
async def export_markdown(
    session_id: str,
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Export the full War Room Blueprint as a downloadable Markdown dossier."""
    stmt = (
        select(ValidationSession)
        .options(selectinload(ValidationSession.logs))
        .where(ValidationSession.id == session_id)
    )
    row = (await db.execute(stmt)).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Session not found")

    detail = _to_session_detail(row)
    md_content = render_markdown_dossier(detail)
    filename = f"hackforge_blueprint_{session_id[:8]}.md"
    return Response(
        content=md_content,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
