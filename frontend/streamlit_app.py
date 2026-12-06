"""HackForge — Premium Multi-Agent Hackathon Validation & MVP Studio (Streamlit Frontend)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import streamlit as st
import uvicorn

from components import (
    render_blueprint_hero,
    render_pipeline_monitor,
    render_tab_execution,
    render_tab_mvp,
    render_tab_pitch,
    render_tab_problem,
    render_topbar,
)
from presets import TRACK_PRESETS
from styles import HACKFORGE_CSS

def _sync_streamlit_secrets_to_env() -> None:
    """Forward Streamlit Cloud secrets into os.environ before loading backend config."""
    secret_keys = (
        "GOOGLE_API_KEY",
        "TAVILY_API_KEY",
        "DATABASE_URL",
        "CHECKPOINT_DB_PATH",
        "GEMINI_FLASH_MODEL",
        "GEMINI_PRO_MODEL",
        "HACKFORGE_API_URL",
    )
    try:
        for key in secret_keys:
            if key in st.secrets and st.secrets[key]:
                os.environ.setdefault(key, str(st.secrets[key]))
    except Exception:
        pass


_sync_streamlit_secrets_to_env()
API_URL = os.getenv("HACKFORGE_API_URL", "http://127.0.0.1:8000").rstrip("/")


@st.cache_resource(show_spinner="Starting embedded HackForge AI engine...")
def _ensure_embedded_backend(api_url: str) -> bool:
    """Start FastAPI + LangGraph in a background daemon thread for single-app deployments."""
    parsed = urlparse(api_url)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or 8000

    # Reuse external or already-running backend if reachable
    try:
        r = httpx.get(f"{api_url}/health", timeout=1.0)
        if r.status_code == 200:
            return True
    except Exception:
        pass

    if host not in {"127.0.0.1", "localhost", "0.0.0.0"}:
        return False

    root_dir = Path(__file__).resolve().parents[1]
    backend_dir = root_dir / "backend"
    if str(backend_dir) not in sys.path:
        sys.path.insert(0, str(backend_dir))

    # Ensure SQLite paths resolve to a writable directory (important on Streamlit Cloud)
    data_dir = root_dir if os.access(root_dir, os.W_OK) else Path(tempfile.gettempdir())
    db_file = (data_dir / "hackforge.db").as_posix()
    ckpt_file = (data_dir / "hackforge_checkpoints.db").as_posix()
    os.environ.setdefault("DATABASE_URL", f"sqlite+aiosqlite:///{db_file}")
    os.environ.setdefault("CHECKPOINT_DB_PATH", ckpt_file)

    from app.main import app as fastapi_app

    config = uvicorn.Config(
        fastapi_app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None  # Safe inside non-main thread

    thread = threading.Thread(target=server.run, daemon=True, name="hackforge-uvicorn")
    thread.start()

    for _ in range(50):
        try:
            r = httpx.get(f"{api_url}/health", timeout=0.5)
            if r.status_code == 200:
                return True
        except Exception:
            time.sleep(0.2)
    return False

st.set_page_config(
    page_title="HackForge · Multi-Agent MVP Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(HACKFORGE_CSS, unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# API Client Helpers
# ---------------------------------------------------------------------------
def api_get_health() -> dict[str, Any] | None:
    try:
        r = httpx.get(f"{API_URL}/health", timeout=2.5)
        if r.status_code == 200:
            return r.json()
    except Exception:
        return None
    return None


def api_list_sessions() -> list[dict[str, Any]]:
    try:
        r = httpx.get(f"{API_URL}/api/v1/sessions", timeout=4.0)
        if r.status_code == 200:
            return r.json()
    except Exception:
        return []
    return []


def api_get_session(session_id: str) -> dict[str, Any] | None:
    try:
        r = httpx.get(f"{API_URL}/api/v1/sessions/{session_id}", timeout=8.0)
        if r.status_code == 200:
            return r.json()
    except Exception:
        return None
    return None


def api_export_markdown(session_id: str) -> str | None:
    try:
        r = httpx.get(f"{API_URL}/api/v1/sessions/{session_id}/export/markdown", timeout=8.0)
        if r.status_code == 200:
            return r.text
    except Exception:
        return None
    return None


def api_delete_session(session_id: str) -> bool:
    try:
        r = httpx.delete(f"{API_URL}/api/v1/sessions/{session_id}", timeout=5.0)
        return r.status_code == 204
    except Exception:
        return False


def _init_session_state() -> None:
    default_preset = TRACK_PRESETS["HealthTech"]
    if "problem_input" not in st.session_state:
        st.session_state.problem_input = default_preset["problem"]
    if "duration_input" not in st.session_state:
        st.session_state.duration_input = default_preset["duration"]
    if "constraints_input" not in st.session_state:
        st.session_state.constraints_input = default_preset["constraints"]
    if "team_members" not in st.session_state:
        st.session_state.team_members = [dict(m) for m in default_preset["team"]]
    if "active_session" not in st.session_state:
        st.session_state.active_session = None
    if "google_key_override" not in st.session_state:
        st.session_state.google_key_override = ""
    if "tavily_key_override" not in st.session_state:
        st.session_state.tavily_key_override = ""
    if "pipeline_nodes" not in st.session_state:
        st.session_state.pipeline_nodes = {}
    if "pipeline_pivots" not in st.session_state:
        st.session_state.pipeline_pivots = []


def _apply_preset(track_key: str) -> None:
    preset = TRACK_PRESETS[track_key]
    st.session_state.problem_input = preset["problem"]
    st.session_state.duration_input = preset["duration"]
    st.session_state.constraints_input = preset["constraints"]
    st.session_state.team_members = [dict(m) for m in preset["team"]]
    st.session_state.active_session = None


def _stream_validation_run(payload: dict[str, Any], monitor_placeholder: Any) -> dict[str, Any] | None:
    """POST /validate then consume SSE events in real time updating the live pipeline UI."""
    node_states: dict[str, dict[str, Any]] = {
        "problem_deconstructor": {"status": "queued"},
        "market_scanner": {"status": "queued"},
        "mvp_architect": {"status": "queued"},
        "pitch_coach": {"status": "queued"},
    }
    pivot_events: list[dict[str, Any]] = []

    with monitor_placeholder.container():
        render_pipeline_monitor(node_states, pivot_events)

    resp = httpx.post(f"{API_URL}/api/v1/sessions/validate", json=payload, timeout=15.0)
    if resp.status_code != 202:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        st.error(f"Validation could not start ({resp.status_code}): {detail}")
        return None

    session_id = resp.json()["session_id"]

    with httpx.stream(
        "GET",
        f"{API_URL}/api/v1/sessions/{session_id}/stream",
        timeout=240.0,
    ) as stream_resp:
        current_event = "message"
        data_lines: list[str] = []

        for raw_line in stream_resp.iter_lines():
            line = raw_line.strip()
            if not line:
                if data_lines:
                    raw_json = "\n".join(data_lines)
                    data_lines = []
                    try:
                        ev_data = json.loads(raw_json)
                    except json.JSONDecodeError:
                        ev_data = {}

                    if current_event == "node_started":
                        node = ev_data.get("node", "")
                        node_states[node] = {
                            "status": "active",
                            "message": ev_data.get("message", "Processing..."),
                            "attempt": ev_data.get("attempt", 1),
                        }
                    elif current_event == "search_completed":
                        node = ev_data.get("node", "market_scanner")
                        node_states[node] = {
                            "status": "active",
                            "message": ev_data.get("message", "Evaluating prior art..."),
                        }
                    elif current_event == "node_completed":
                        node = ev_data.get("node", "")
                        summary_msg = "Completed cleanly"
                        if node == "problem_deconstructor":
                            title = (ev_data.get("data") or {}).get("selected_angle", {}).get("title", "")
                            summary_msg = f"Selected angle: {title}" if title else summary_msg
                        elif node == "market_scanner":
                            score = (ev_data.get("data") or {}).get("novelty_score", "?")
                            verdict = (ev_data.get("data") or {}).get("saturation_verdict", "")
                            summary_msg = f"Novelty {score}/10 · Verdict: {verdict}"
                        elif node == "mvp_architect":
                            feats = len((ev_data.get("data") or {}).get("core_features") or [])
                            summary_msg = f"Scoped {feats} core features, API routes & DB schema"
                        elif node == "pitch_coach":
                            summary_msg = "3-min demo script & 5 judge Q&A pairs ready"

                        node_states[node] = {
                            "status": "done",
                            "latency_ms": ev_data.get("latency_ms"),
                            "attempt": ev_data.get("attempt", 1),
                            "message": summary_msg,
                        }
                    elif current_event == "pivot_triggered":
                        pivot_events.append(ev_data)
                        node_states["problem_deconstructor"] = {
                            "status": "active",
                            "message": "Pivoting to a differentiated angle...",
                        }
                    elif current_event == "pipeline_failed":
                        st.error(f"Pipeline error: {ev_data.get('error', 'Unknown error')}")
                        return None
                    elif current_event == "pipeline_completed":
                        st.session_state.pipeline_nodes = node_states
                        st.session_state.pipeline_pivots = pivot_events
                        with monitor_placeholder.container():
                            render_pipeline_monitor(node_states, pivot_events)
                        return api_get_session(session_id)

                    with monitor_placeholder.container():
                        render_pipeline_monitor(node_states, pivot_events)
                continue

            if line.startswith("event:"):
                current_event = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].strip())

    return api_get_session(session_id)


# ---------------------------------------------------------------------------
# Main Application Render
# ---------------------------------------------------------------------------
_init_session_state()
_ensure_embedded_backend(API_URL)
health = api_get_health()
render_topbar(health)

# Sidebar: Engine Settings & Persisted Session Archive
with st.sidebar:
    st.markdown(
        '<div style="font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.08em; color:#2563EB; margin-bottom:6px;">Workspace</div>'
        '<div style="font-size:20px; font-weight:800; color:#0F172A; margin-bottom:12px;">Studio Controls</div>',
        unsafe_allow_html=True,
    )

    if st.button("+ New Validation Run", use_container_width=True, type="primary"):
        st.session_state.active_session = None
        st.rerun()

    has_server_google = bool(health and health.get("has_google_key"))
    has_any_google = has_server_google or bool(st.session_state.google_key_override.strip())

    with st.expander("Engine & API Keys", expanded=not has_any_google):
        default_mode_idx = 0 if has_any_google else 1
        exec_mode_label = st.radio(
            "Execution Mode",
            options=[
                "Live Gemini Agents",
                "Showcase Simulation (No API Key)",
            ],
            index=default_mode_idx,
            help="Live mode executes LangGraph + Gemini + Tavily/DuckDuckGo. Showcase Simulation demonstrates the full pivot & blueprint flow deterministically.",
        )
        st.session_state.google_key_override = st.text_input(
            "Gemini API Key (optional override)",
            value=st.session_state.google_key_override,
            type="password",
            placeholder="AIza...",
        )
        st.session_state.tavily_key_override = st.text_input(
            "Tavily Key (optional, DDG fallback active)",
            value=st.session_state.tavily_key_override,
            type="password",
            placeholder="tvly-...",
        )

    st.markdown("<hr style='margin:14px 0; border-color:#E2E8F0;'>", unsafe_allow_html=True)
    st.markdown(
        '<div style="font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.08em; color:#475569; margin-bottom:10px;">Past War Room Sessions</div>',
        unsafe_allow_html=True,
    )

    sessions = api_list_sessions()
    if not sessions:
        st.caption("No saved validations yet. Launch your first run on the right.")
    else:
        for item in sessions:
            title = item.get("title") or "Untitled Sprint"
            score = item.get("novelty_score")
            dur = item.get("duration_hours", 24)
            badge = f"{score}/10 · {dur}h" if score is not None else f"{item.get('status')} · {dur}h"
            btn_label = f"{title[:28]}{'…' if len(title) > 28 else ''}  [{badge}]"
            if st.button(btn_label, key=f"hist_{item['id']}", use_container_width=True):
                loaded = api_get_session(item["id"])
                if loaded:
                    st.session_state.active_session = loaded
                    st.rerun()


# ---------------------------------------------------------------------------
# View A: 4-Tab Blueprint Studio (when a completed session is loaded)
# ---------------------------------------------------------------------------
active = st.session_state.active_session
if active and active.get("status") == "COMPLETED":
    render_blueprint_hero(active)

    # Action bar
    b_col1, b_col2, b_col3, _ = st.columns([1.2, 1.4, 1.0, 2.4], gap="small")
    with b_col1:
        if st.button("← Back to War Room", use_container_width=True):
            st.session_state.active_session = None
            st.rerun()
    with b_col2:
        md_doc = api_export_markdown(active["id"]) or ""
        st.download_button(
            "Download Markdown (.md)",
            data=md_doc,
            file_name=f"hackforge_blueprint_{active['id'][:8]}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with b_col3:
        if st.button("Delete Session", use_container_width=True):
            if api_delete_session(active["id"]):
                st.session_state.active_session = None
                st.rerun()

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Problem & Novelty Brief",
            "24-Hour MVP Spec",
            "Team Execution Board",
            "Pitch & Judge Q&A",
        ]
    )

    with tab1:
        render_tab_problem(active)
    with tab2:
        render_tab_mvp(active)
    with tab3:
        render_tab_execution(active)
    with tab4:
        render_tab_pitch(active)

    # Targeted Node Regeneration (Human-in-the-Loop)
    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)
    with st.expander("Targeted Stage Regeneration (Tweak Architecture or Pitch)", expanded=False):
        st.markdown(
            "<p class='hf-body'>Refine your stack, database choice, or pitch angle without re-running the Market &amp; Clone Scanner.</p>",
            unsafe_allow_html=True,
        )
        rc1, rc2 = st.columns([1, 2.4], gap="medium")
        with rc1:
            target_node = st.selectbox(
                "Stage to Regenerate",
                options=["mvp_architect", "pitch_coach"],
                format_func=lambda x: "03 · MVP Architect (+ sync Pitch)" if x == "mvp_architect" else "04 · Pitch & Demo Coach",
            )
        with rc2:
            override_txt = st.text_input(
                "Override Instruction",
                placeholder="e.g., Switch database to PostgreSQL and focus the live demo on a WhatsApp webhook simulator.",
            )

        if st.button("Regenerate Selected Stage", type="primary"):
            if len(override_txt.strip()) < 5:
                st.warning("Enter an instruction (at least 5 characters) describing what to adjust.")
            else:
                with st.spinner("Regenerating stage with Gemini..."):
                    r = httpx.post(
                        f"{API_URL}/api/v1/sessions/{active['id']}/rerun-node",
                        json={
                            "target_node": target_node,
                            "override_instruction": override_txt.strip(),
                            "google_api_key_override": st.session_state.google_key_override or None,
                        },
                        timeout=90.0,
                    )
                    if r.status_code == 200:
                        st.session_state.active_session = r.json()
                        st.rerun()
                    else:
                        st.error(r.json().get("detail", r.text))


# ---------------------------------------------------------------------------
# View B: Kickoff War Room (Input Form + Live Multi-Agent Pipeline)
# ---------------------------------------------------------------------------
else:
    if not health:
        st.warning(
            f"FastAPI backend is not reachable at `{API_URL}`. Start it with `uvicorn app.main:app --reload --port 8000` inside `backend/`."
        )

    # Track Preset Quick-Pills
    st.markdown(
        '<div class="hf-section-kicker">Quick-Start Hackathon Tracks</div>',
        unsafe_allow_html=True,
    )
    preset_cols = st.columns(len(TRACK_PRESETS), gap="small")
    for col, (track_key, preset) in zip(preset_cols, TRACK_PRESETS.items()):
        with col:
            if st.button(track_key, key=f"preset_{track_key}", use_container_width=True):
                _apply_preset(track_key)
                st.rerun()

    left_col, right_col = st.columns([1.22, 0.95], gap="large")

    with left_col:
        st.markdown(
            '<div class="hf-card-static" style="padding:20px 22px 10px 22px;">'
            '<div class="hf-section-kicker">Step 1 &middot; Problem &amp; Constraints</div>'
            '<div class="hf-card-title">Hackathon Brief</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        st.session_state.problem_input = st.text_area(
            "Problem Statement or Open Theme",
            value=st.session_state.problem_input,
            height=135,
            placeholder="Describe the hackathon prompt, target industry, or problem you want to tackle...",
        )

        d_col, c_col = st.columns([0.9, 1.6], gap="medium")
        with d_col:
            durations = [12, 24, 36, 48, 72]
            curr_idx = durations.index(st.session_state.duration_input) if st.session_state.duration_input in durations else 1
            st.session_state.duration_input = st.selectbox(
                "Sprint Duration",
                options=durations,
                index=curr_idx,
                format_func=lambda h: f"{h} Hours",
            )
        with c_col:
            st.session_state.constraints_input = st.text_input(
                "Hard Constraints (Optional)",
                value=st.session_state.constraints_input,
                placeholder="e.g., Must use Gemini API, free-tier hosting only",
            )

        st.markdown("<div style='height:8px;'></div>", unsafe_allow_html=True)
        st.markdown(
            '<div class="hf-card-static" style="padding:18px 22px 10px 22px;">'
            '<div class="hf-section-kicker">Step 2 &middot; Capabilities</div>'
            '<div class="hf-card-title">Team Roster &amp; Tech Stack</div>'
            '</div>',
            unsafe_allow_html=True,
        )

        updated_members: list[dict[str, str]] = []
        remove_idx: int | None = None
        for idx, member in enumerate(st.session_state.team_members):
            m1, m2, m3 = st.columns([1.0, 1.85, 0.35], gap="small")
            with m1:
                name_val = st.text_input(
                    "Name" if idx == 0 else f"Member {idx + 1}",
                    value=member.get("name", ""),
                    key=f"mem_name_{idx}",
                    label_visibility="visible" if idx == 0 else "collapsed",
                    placeholder="Teammate name",
                )
            with m2:
                skills_val = st.text_input(
                    "Technical Skills" if idx == 0 else f"Skills {idx + 1}",
                    value=member.get("skills", ""),
                    key=f"mem_skills_{idx}",
                    label_visibility="visible" if idx == 0 else "collapsed",
                    placeholder="Python, FastAPI, React, SQL...",
                )
            with m3:
                if idx == 0:
                    st.markdown("<div style='height:31px;'></div>", unsafe_allow_html=True)
                if len(st.session_state.team_members) > 1:
                    if st.button("×", key=f"del_mem_{idx}", help="Remove member"):
                        remove_idx = idx
            updated_members.append({"name": name_val, "skills": skills_val})

        st.session_state.team_members = updated_members
        if remove_idx is not None:
            st.session_state.team_members.pop(remove_idx)
            st.rerun()

        add_col, launch_col = st.columns([0.8, 1.6], gap="medium")
        with add_col:
            if len(st.session_state.team_members) < 6:
                if st.button("+ Add Teammate", use_container_width=True):
                    st.session_state.team_members.append({"name": "", "skills": ""})
                    st.rerun()
        with launch_col:
            launch_clicked = st.button(
                "Validate & Forge MVP Blueprint",
                type="primary",
                use_container_width=True,
                disabled=(health is None),
            )

    with right_col:
        monitor_placeholder = st.empty()
        with monitor_placeholder.container():
            render_pipeline_monitor(
                st.session_state.pipeline_nodes,
                st.session_state.pipeline_pivots,
            )

    if launch_clicked:
        clean_problem = st.session_state.problem_input.strip()
        clean_team = [
            {"name": m["name"].strip(), "skills": m["skills"].strip()}
            for m in st.session_state.team_members
            if m["name"].strip() and m["skills"].strip()
        ]
        if len(clean_problem) < 20:
            st.error("Please provide at least 20 characters describing your hackathon problem statement.")
        elif not clean_team:
            st.error("Add at least 1 team member with both a name and technical skills.")
        else:
            mode_val = "demo" if "Simulation" in exec_mode_label else "autonomous"
            req_payload = {
                "problem_statement": clean_problem,
                "duration_hours": st.session_state.duration_input,
                "team_members": clean_team,
                "custom_constraints": st.session_state.constraints_input.strip() or None,
                "execution_mode": mode_val,
                "google_api_key_override": st.session_state.google_key_override.strip() or None,
                "tavily_api_key_override": st.session_state.tavily_key_override.strip() or None,
            }
            completed_session = _stream_validation_run(req_payload, monitor_placeholder)
            if completed_session and completed_session.get("status") == "COMPLETED":
                st.session_state.active_session = completed_session
                st.rerun()
