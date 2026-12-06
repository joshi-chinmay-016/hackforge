"""Reusable, XSS-safe HTML/SVG UI components for the HackForge Studio."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st


def _esc(val: Any) -> str:
    return html.escape(str(val or ""))


def _compact_html(raw: str) -> str:
    """Strip leading whitespace per line so Markdown never treats HTML as a code block."""
    return "\n".join(line.lstrip() for line in raw.splitlines() if line.strip())


def render_topbar(health: dict[str, Any] | None) -> None:
    """Render the crisp top command header with engine readiness pills."""
    api_ok = bool(health and health.get("status") == "ok")
    has_gemini = bool(health and health.get("has_google_key"))
    has_tavily = bool(health and health.get("has_tavily_key"))

    api_pill = (
        '<span class="hf-pill hf-pill-emerald"><span class="hf-dot hf-dot-emerald"></span>Engine Online</span>'
        if api_ok
        else '<span class="hf-pill hf-pill-coral"><span class="hf-dot hf-dot-amber"></span>API Offline</span>'
    )
    gemini_pill = (
        '<span class="hf-pill hf-pill-cobalt">Gemini 2.5 Connected</span>'
        if has_gemini
        else '<span class="hf-pill hf-pill-amber">Gemini Key Needed (or Demo Mode)</span>'
    )
    search_pill = (
        '<span class="hf-pill hf-pill-indigo">Search: Tavily + DDG</span>'
        if has_tavily
        else '<span class="hf-pill">Search: DuckDuckGo Fallback</span>'
    )

    logo_svg = (
        '<svg width="24" height="24" viewBox="0 0 24 24" fill="none" '
        'stroke="#FFFFFF" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 2L3 7l9 5 9-5-9-5z"/>'
        '<path d="M3 12l9 5 9-5"/>'
        '<path d="M3 17l9 5 9-5"/>'
        '</svg>'
    )

    markup = _compact_html(
        f"""
        <div class="hf-topbar hf-animate-in">
          <div class="hf-brand-wrap">
            <div class="hf-brand-logo">{logo_svg}</div>
            <div>
              <div class="hf-brand-title">HackForge</div>
              <div class="hf-brand-sub">Multi-Agent Idea Validation, Clone Detection &amp; 24-Hour MVP Studio</div>
            </div>
          </div>
          <div class="hf-status-strip">
            {api_pill}
            {gemini_pill}
            {search_pill}
          </div>
        </div>
        """
    )
    st.markdown(markup, unsafe_allow_html=True)


PIPELINE_STAGES = [
    ("problem_deconstructor", "01", "Problem Deconstructor", "Gemini 2.5 Flash · Persona, pain & angles"),
    ("market_scanner", "02", "Market & Clone Scanner", "Tavily / DDG · Live prior-art & novelty gate"),
    ("mvp_architect", "03", "MVP Architect", "Gemini 2.5 Pro · Rule-of-3 spec, DB & tasks"),
    ("pitch_coach", "04", "Pitch & Demo Coach", "Gemini 2.5 Flash · 3-min script & judge Q&A"),
]


def render_pipeline_monitor(
    node_states: dict[str, dict[str, Any]],
    pivot_events: list[dict[str, Any]],
) -> None:
    """Render the live 4-stage cyclic LangGraph pipeline monitor."""
    rows_html: list[str] = []
    for key, num, title, subtitle in PIPELINE_STAGES:
        info = node_states.get(key, {})
        status = info.get("status", "queued")  # queued | active | done
        msg = info.get("message") or subtitle
        latency_ms = info.get("latency_ms")
        attempt = info.get("attempt", 1)

        row_cls = "is-active" if status == "active" else ("is-done" if status == "done" else "")
        badge_cls = status

        if status == "done":
            badge_inner = "&#10003;"
        else:
            badge_inner = num

        right_pill = ""
        if status == "active":
            right_pill = '<span class="hf-pill hf-pill-cobalt"><span class="hf-dot hf-dot-cobalt"></span>Running</span>'
        elif status == "done" and latency_ms is not None:
            sec = latency_ms / 1000.0
            attempt_tag = f" · pass #{attempt}" if attempt > 1 else ""
            right_pill = f'<span class="hf-pill hf-pill-emerald">{sec:.1f}s{attempt_tag}</span>'
        else:
            right_pill = '<span class="hf-pill">Queued</span>'

        shimmer = '<div class="hf-shimmer-bar"></div>' if status == "active" else ""

        rows_html.append(
            _compact_html(
                f"""
                <div class="hf-node-row {row_cls}">
                  <div class="hf-node-badge {badge_cls}">{badge_inner}</div>
                  <div style="flex:1; min-width:0;">
                    <div style="display:flex; justify-content:space-between; align-items:center; gap:10px; flex-wrap:wrap;">
                      <span style="font-size:17px; font-weight:700; color:#0F172A;">{_esc(title)}</span>
                      {right_pill}
                    </div>
                    <div style="font-size:15px; color:#475569; margin-top:4px; line-height:1.45;">{_esc(msg)}</div>
                    {shimmer}
                  </div>
                </div>
                """
            )
        )

    pivot_html = ""
    for pv in pivot_events:
        pivot_html += _compact_html(
            f"""
            <div class="hf-pivot-banner">
              <div style="font-size:14.5px; font-weight:700; color:#92400E; margin-bottom:4px;">
                Auto-Pivot #{pv.get('pivot_number', 1)} Triggered &middot; Novelty {pv.get('novelty_score', '?')}/10
              </div>
              <div style="font-size:15px; color:#78350F; line-height:1.5;">
                Rejected <strong>{_esc(pv.get('rejected_title', 'initial angle'))}</strong>: {_esc(pv.get('reason', ''))}
              </div>
            </div>
            """
        )

    panel = _compact_html(
        f"""
        <div class="hf-card-static">
          <div class="hf-section-kicker">LangGraph State Machine</div>
          <div class="hf-card-title">Live Multi-Agent Pipeline</div>
          {''.join(rows_html)}
          {pivot_html}
        </div>
        """
    )
    st.markdown(panel, unsafe_allow_html=True)


def render_blueprint_hero(session: dict[str, Any]) -> None:
    """Render the top Blueprint Studio hero with animated SVG radial novelty gauge."""
    title = session.get("title") or "Validated Hackathon Blueprint"
    pitch = session.get("pitch_blueprint") or {}
    brief = session.get("problem_brief") or {}
    market = session.get("market_report") or {}

    tagline = (
        pitch.get("tagline")
        or (brief.get("selected_angle") or {}).get("one_liner")
        or "Time-boxed execution architecture and pitch dossier."
    )

    score = int(session.get("novelty_score") or market.get("novelty_score") or 0)
    pivots = int(session.get("pivot_count") or 0)
    duration = int(session.get("duration_hours") or 24)
    exec_ms = session.get("execution_time_ms")
    tokens = int(session.get("total_tokens_used") or 0)

    # Radial gauge math (r=40, circumference = 251.2)
    circumference = 251.2
    pct = max(0.0, min(1.0, score / 10.0))
    dash_offset = circumference * (1.0 - pct)

    if score >= 7:
        stroke_color = "#059669"
        verdict_label = "High Differentiation"
        verdict_cls = "hf-pill-emerald"
    elif score >= 5:
        stroke_color = "#2563EB"
        verdict_label = "Defensible Niche"
        verdict_cls = "hf-pill-cobalt"
    else:
        stroke_color = "#D97706"
        verdict_label = "Crowded Space"
        verdict_cls = "hf-pill-amber"

    exec_pill = (
        f'<span class="hf-pill">{exec_ms / 1000:.1f}s runtime</span>'
        if exec_ms is not None
        else ""
    )
    pivot_pill = (
        f'<span class="hf-pill hf-pill-amber">{pivots} Auto-Pivot{"s" if pivots != 1 else ""}</span>'
        if pivots > 0
        else '<span class="hf-pill hf-pill-emerald">Passed 1st Scan</span>'
    )

    markup = _compact_html(
        f"""
        <div class="hf-hero hf-animate-in">
          <div style="flex:1; min-width:300px;">
            <div style="display:flex; align-items:center; gap:8px; flex-wrap:wrap; margin-bottom:6px;">
              <span class="hf-pill hf-pill-indigo">{duration}h Sprint Blueprint</span>
              {pivot_pill}
              {exec_pill}
              <span class="hf-pill">{tokens:,} tokens</span>
            </div>
            <div class="hf-hero-title">{_esc(title)}</div>
            <p class="hf-hero-tagline">{_esc(tagline)}</p>
          </div>
          <div class="hf-gauge-box">
            <div style="position:relative; width:88px; height:88px;">
              <svg class="hf-gauge-svg" viewBox="0 0 96 96">
                <circle class="hf-gauge-track" cx="48" cy="48" r="40"></circle>
                <circle class="hf-gauge-arc" cx="48" cy="48" r="40"
                  stroke="{stroke_color}"
                  stroke-dasharray="{circumference}"
                  stroke-dashoffset="{dash_offset:.1f}"></circle>
              </svg>
              <div style="position:absolute; inset:0; display:flex; flex-direction:column; align-items:center; justify-content:center;">
                <span style="font-size:24px; font-weight:800; color:#0F172A; line-height:1;">{score}</span>
                <span style="font-size:12px; font-weight:600; color:#64748B;">/ 10</span>
              </div>
            </div>
            <div>
              <div style="font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#64748B;">Novelty Score</div>
              <div style="margin-top:6px;"><span class="hf-pill {verdict_cls}">{verdict_label}</span></div>
            </div>
          </div>
        </div>
        """
    )
    st.markdown(markup, unsafe_allow_html=True)


def render_tab_problem(session: dict[str, Any]) -> None:
    """Tab 1: Problem Deconstruction, Differentiator Hook & Prior-Art Clone Scan."""
    brief = session.get("problem_brief") or {}
    market = session.get("market_report") or {}
    angle = brief.get("selected_angle") or {}

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown(
            _compact_html(
                f"""
                <div class="hf-card hf-animate-in">
                  <div class="hf-section-kicker">Target User &amp; Friction</div>
                  <div class="hf-card-title">Target Persona</div>
                  <p class="hf-body">{_esc(brief.get('target_persona', '—'))}</p>
                  <hr style="border:none; border-top:1px solid #E2E8F0; margin:16px 0;">
                  <div class="hf-card-title">Core Pain Point</div>
                  <p class="hf-body">{_esc(brief.get('core_pain_point', '—'))}</p>
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    with col2:
        constraints = brief.get("hard_constraints") or []
        chips = "".join(
            f'<div class="hf-task-item"><span style="color:#2563EB; font-weight:700;">&bull;</span><span>{_esc(c)}</span></div>'
            for c in constraints
        )
        st.markdown(
            _compact_html(
                f"""
                <div class="hf-card hf-animate-in">
                  <div class="hf-section-kicker">Validated Mechanism</div>
                  <div class="hf-card-title">{_esc(angle.get('title', 'Selected Solution'))}</div>
                  <p class="hf-body" style="margin-bottom:14px;">{_esc(angle.get('core_mechanism', '—'))}</p>
                  <div class="hf-section-kicker" style="margin-top:12px;">Hard Engineering Constraints</div>
                  {chips}
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    hook = market.get("differentiator_hook") or "—"
    st.markdown(
        _compact_html(
            f"""
            <div class="hf-card hf-animate-in" style="border-left:4px solid #059669; background:linear-gradient(135deg, #FFFFFF 0%, #ECFDF5 100%);">
              <div class="hf-section-kicker" style="color:#059669;">Defensible Differentiator Hook</div>
              <div style="font-size:18.5px; font-weight:700; color:#0F172A; line-height:1.5;">{_esc(hook)}</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    existing = market.get("existing_projects") or []
    st.markdown(
        '<div class="hf-section-kicker" style="margin-top:8px;">Live Prior-Art &amp; Clone Scan</div>',
        unsafe_allow_html=True,
    )
    if existing:
        comp_cards = []
        for proj in existing:
            platform = proj.get("platform", "Web")
            badge_cls = (
                "hf-pill-indigo"
                if platform == "GitHub"
                else ("hf-pill-cobalt" if platform == "Devpost" else "hf-pill-amber")
            )
            url = _esc(proj.get("url", "#"))
            comp_cards.append(
                _compact_html(
                    f"""
                    <div class="hf-comp-row">
                      <div style="flex:1; min-width:0;">
                        <a class="hf-comp-link" href="{url}" target="_blank" rel="noopener noreferrer">{_esc(proj.get('name', 'Project'))} &#8599;</a>
                        <div style="font-size:15.5px; color:#334155; margin-top:4px; line-height:1.5;">{_esc(proj.get('overlap_summary', ''))}</div>
                        <div style="font-size:13.5px; color:#64748B; margin-top:4px; word-break:break-all;" class="hf-mono">{url}</div>
                      </div>
                      <span class="hf-pill {badge_cls}">{_esc(platform)}</span>
                    </div>
                    """
                )
            )
        st.markdown("".join(comp_cards), unsafe_allow_html=True)
    else:
        st.markdown(
            '<div class="hf-card-static"><p class="hf-body">No direct open-source or Devpost duplicates detected in live search results.</p></div>',
            unsafe_allow_html=True,
        )

    alts = brief.get("alternative_angles") or []
    if alts:
        with st.expander("View Backup Solution Angles", expanded=False):
            for alt in alts:
                st.markdown(
                    _compact_html(
                        f"""
                        <div class="hf-card-static" style="margin-bottom:10px;">
                          <div class="hf-card-title" style="font-size:18px;">{_esc(alt.get('title'))}</div>
                          <p class="hf-body"><strong>One-liner:</strong> {_esc(alt.get('one_liner'))}</p>
                          <p class="hf-body" style="margin-top:6px;"><strong>Mechanism:</strong> {_esc(alt.get('core_mechanism'))}</p>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )


def render_tab_mvp(session: dict[str, Any]) -> None:
    """Tab 2: 24-Hour MVP Spec — Stack, Rule of 3, Endpoints, Schema & Repo Tree."""
    mvp = session.get("mvp_spec") or {}
    stack = mvp.get("recommended_stack") or {}

    if stack:
        cols = st.columns(len(stack), gap="medium")
        for col, (layer, choice) in zip(cols, stack.items()):
            with col:
                st.markdown(
                    _compact_html(
                        f"""
                        <div class="hf-card hf-animate-in" style="padding:16px 18px; height:100%;">
                          <div class="hf-section-kicker">{_esc(layer.replace('_', ' '))}</div>
                          <div style="font-size:16.5px; font-weight:700; color:#0F172A; line-height:1.4;">{_esc(choice)}</div>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

    c_in, c_cut = st.columns(2, gap="large")
    with c_in:
        core = mvp.get("core_features") or []
        items = "".join(
            f'<div class="hf-task-item" style="background:#FFFFFF; border:1px solid #A7F3D0;">'
            f'<span style="color:#059669; font-weight:800;">0{i}</span>'
            f'<span>{_esc(f)}</span></div>'
            for i, f in enumerate(core, 1)
        )
        st.markdown(
            _compact_html(
                f"""
                <div class="hf-scope-in hf-animate-in">
                  <div class="hf-section-kicker" style="color:#059669;">Rule of 3 &middot; Strictly In Scope</div>
                  <div class="hf-card-title">Core MVP Features</div>
                  {items}
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    with c_cut:
        cuts = mvp.get("cut_features") or []
        items = "".join(
            f'<div class="hf-task-item" style="background:#FFFFFF; border:1px solid #FECDD3;">'
            f'<span style="color:#E11D48; font-weight:800;">&times;</span>'
            f'<span style="text-decoration:line-through; color:#64748B;">{_esc(f)}</span></div>'
            for f in cuts
        )
        st.markdown(
            _compact_html(
                f"""
                <div class="hf-scope-cut hf-animate-in">
                  <div class="hf-section-kicker" style="color:#E11D48;">Scope Discipline &middot; Explicitly Banned</div>
                  <div class="hf-card-title">Cut Features (Do Not Build)</div>
                  {items}
                </div>
                """
            ),
            unsafe_allow_html=True,
        )

    endpoints = mvp.get("api_endpoints") or []
    if endpoints:
        ep_cards = []
        for ep in endpoints:
            method = ep.get("method", "GET")
            ep_cards.append(
                _compact_html(
                    f"""
                    <div class="hf-comp-row" style="flex-direction:column; gap:8px;">
                      <div style="display:flex; align-items:center; gap:12px; flex-wrap:wrap;">
                        <span class="hf-method hf-method-{_esc(method)}">{_esc(method)}</span>
                        <span class="hf-mono" style="font-size:16px; font-weight:700; color:#0F172A;">{_esc(ep.get('path'))}</span>
                      </div>
                      <div style="font-size:15.5px; color:#334155;">{_esc(ep.get('purpose'))}</div>
                      <div style="display:flex; gap:18px; flex-wrap:wrap; font-size:14px; color:#475569;">
                        <span><strong>Req:</strong> <code class="hf-mono">{_esc(ep.get('request_payload'))}</code></span>
                        <span><strong>Res:</strong> <code class="hf-mono">{_esc(ep.get('response_payload'))}</code></span>
                      </div>
                    </div>
                    """
                )
            )
        st.markdown(
            '<div class="hf-section-kicker" style="margin-top:8px;">REST API Surface</div>'
            + "".join(ep_cards),
            unsafe_allow_html=True,
        )

    col_db, col_tree = st.columns([1.1, 0.9], gap="large")
    with col_db:
        tables = mvp.get("db_schema") or []
        tbl_html = []
        for tbl in tables:
            cols_html = "".join(
                f'<div style="font-size:14.5px; padding:6px 10px; background:#F8FAFC; border-radius:8px; margin-bottom:6px; color:#1E293B;" class="hf-mono">{_esc(col)}</div>'
                for col in (tbl.get("columns") or [])
            )
            tbl_html.append(
                _compact_html(
                    f"""
                    <div class="hf-card-static" style="padding:18px 20px;">
                      <div class="hf-section-kicker">Database Table</div>
                      <div class="hf-card-title hf-mono" style="font-size:18px;">{_esc(tbl.get('table_name'))}</div>
                      {cols_html}
                    </div>
                    """
                )
            )
        st.markdown("".join(tbl_html), unsafe_allow_html=True)

    with col_tree:
        st.markdown(
            '<div class="hf-card-static" style="padding:18px 20px;">'
            '<div class="hf-section-kicker">Repository Layout</div>'
            '<div class="hf-card-title">Folder Structure</div>'
            '</div>',
            unsafe_allow_html=True,
        )
        st.code(mvp.get("folder_structure") or "", language="text")


def render_tab_execution(session: dict[str, Any]) -> None:
    """Tab 3: Team Ownership Matrix & Hour-by-Hour Sprint Roadmap."""
    mvp = session.get("mvp_spec") or {}
    matrix = mvp.get("team_task_matrix") or []
    roadmap = mvp.get("hour_by_hour_roadmap") or []

    if matrix:
        st.markdown(
            '<div class="hf-section-kicker">Parallel Ownership Matrix</div>',
            unsafe_allow_html=True,
        )
        cols = st.columns(min(len(matrix), 3), gap="large")
        for idx, split in enumerate(matrix):
            with cols[idx % len(cols)]:
                tasks_html = "".join(
                    f'<div class="hf-task-item"><span style="color:#2563EB; font-weight:700;">&#9744;</span><span>{_esc(t)}</span></div>'
                    for t in (split.get("assigned_tasks") or [])
                )
                st.markdown(
                    _compact_html(
                        f"""
                        <div class="hf-card hf-animate-in">
                          <div style="display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:8px;">
                            <span class="hf-pill hf-pill-cobalt">{_esc(split.get('role_title'))}</span>
                            <span class="hf-pill hf-pill-emerald">{_esc(split.get('estimated_hours'))}h</span>
                          </div>
                          <div class="hf-card-title">{_esc(split.get('member_name'))}</div>
                          {tasks_html}
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

    if roadmap:
        st.markdown(
            '<div class="hf-section-kicker" style="margin-top:8px;">Sprint Checkpoints</div>',
            unsafe_allow_html=True,
        )
        blocks = "".join(
            _compact_html(
                f"""
                <div class="hf-timeline-card">
                  <div style="font-size:16.5px; font-weight:600; color:#0F172A; line-height:1.55;">{_esc(item)}</div>
                </div>
                """
            )
            for item in roadmap
        )
        st.markdown(blocks, unsafe_allow_html=True)


def render_tab_pitch(session: dict[str, Any]) -> None:
    """Tab 4: 30s Elevator Pitch, 3-Min Demo Script, Rubric Alignment & 5 Judge Q&As."""
    pitch = session.get("pitch_blueprint") or {}

    st.markdown(
        _compact_html(
            f"""
            <div class="hf-card hf-animate-in" style="border-left:4px solid #2563EB; background:linear-gradient(135deg, #FFFFFF 0%, #EFF6FF 100%);">
              <div class="hf-section-kicker">30-Second Elevator Hook</div>
              <div style="font-size:18px; font-weight:600; color:#0F172A; line-height:1.6;">&ldquo;{_esc(pitch.get('elevator_pitch_30s', ''))}&rdquo;</div>
            </div>
            """
        ),
        unsafe_allow_html=True,
    )

    segments = pitch.get("demo_script_3min") or []
    if segments:
        st.markdown(
            '<div class="hf-section-kicker" style="margin-top:10px;">3-Minute Choreographed Live Demo</div>',
            unsafe_allow_html=True,
        )
        seg_cards = []
        for seg in segments:
            seg_cards.append(
                _compact_html(
                    f"""
                    <div class="hf-timeline-card">
                      <div style="display:flex; align-items:center; gap:12px; margin-bottom:10px; flex-wrap:wrap;">
                        <span class="hf-time-pill">{_esc(seg.get('timestamp'))}</span>
                        <span style="font-size:18.5px; font-weight:700; color:#0F172A;">{_esc(seg.get('section_title'))}</span>
                      </div>
                      <div style="display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:16px;">
                        <div>
                          <div style="font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#64748B; margin-bottom:4px;">Spoken Narrative</div>
                          <div style="font-size:16px; color:#1E293B; line-height:1.58;">{_esc(seg.get('spoken_script'))}</div>
                        </div>
                        <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-radius:10px; padding:12px 14px;">
                          <div style="font-size:13px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; color:#4F46E5; margin-bottom:4px;">On-Screen Action</div>
                          <div style="font-size:15.5px; color:#334155; line-height:1.55;">{_esc(seg.get('on_screen_action'))}</div>
                        </div>
                      </div>
                    </div>
                    """
                )
            )
        st.markdown("".join(seg_cards), unsafe_allow_html=True)

    rubric = pitch.get("judging_rubric_alignment") or {}
    if rubric:
        st.markdown(
            '<div class="hf-section-kicker" style="margin-top:12px;">Judging Rubric Alignment</div>',
            unsafe_allow_html=True,
        )
        r_cols = st.columns(len(rubric), gap="medium")
        for col, (crit, desc_txt) in zip(r_cols, rubric.items()):
            with col:
                st.markdown(
                    _compact_html(
                        f"""
                        <div class="hf-card hf-animate-in" style="padding:18px; height:100%;">
                          <div class="hf-section-kicker">{_esc(crit)}</div>
                          <p class="hf-body" style="font-size:15.5px !important;">{_esc(desc_txt)}</p>
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )

    qas = pitch.get("judge_qa_prep") or []
    if qas:
        st.markdown(
            '<div class="hf-section-kicker" style="margin-top:12px;">Adversarial Judge Q&amp;A Defense</div>',
            unsafe_allow_html=True,
        )
        for idx, qa in enumerate(qas, 1):
            with st.expander(f"Q{idx}: {qa.get('tough_question', '')}", expanded=(idx == 1)):
                st.markdown(
                    _compact_html(
                        f"""
                        <div style="margin-bottom:10px;">
                          <span class="hf-pill hf-pill-amber">Judge Intent: {_esc(qa.get('judge_intent'))}</span>
                        </div>
                        <div style="font-size:16.5px; color:#0F172A; line-height:1.6; background:#ECFDF5; border:1px solid #A7F3D0; border-radius:12px; padding:14px 16px;">
                          <strong style="color:#065F46;">Winning Answer:</strong> {_esc(qa.get('winning_answer'))}
                        </div>
                        """
                    ),
                    unsafe_allow_html=True,
                )
