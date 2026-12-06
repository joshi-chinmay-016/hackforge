"""Markdown War Room dossier exporter."""

from app.schemas import SessionDetail


def render_markdown_dossier(session: SessionDetail) -> str:
    """Render a complete HackForge validation session into a structured Markdown report."""
    lines: list[str] = []
    title = session.title or "HackForge Validation Blueprint"
    lines.append(f"# {title}")
    lines.append("")
    lines.append(f"- **Session ID:** `{session.id}`")
    lines.append(f"- **Hackathon Duration:** {session.duration_hours} hours")
    lines.append(f"- **Status:** {session.status}")
    if session.novelty_score is not None:
        lines.append(f"- **Novelty Score:** {session.novelty_score}/10")
    lines.append(f"- **Auto-Pivots Performed:** {session.pivot_count}")
    if session.execution_time_ms is not None:
        lines.append(f"- **Validation Time:** {session.execution_time_ms / 1000:.1f}s")
    lines.append("")

    lines.append("## Team Roster")
    for member in session.team_members:
        lines.append(f"- **{member.name}**: {member.skills}")
    lines.append("")

    lines.append("## Original Problem Statement")
    lines.append(f"> {session.problem_statement}")
    if session.custom_constraints:
        lines.append("")
        lines.append(f"**Constraints:** {session.custom_constraints}")
    lines.append("")

    if session.problem_brief:
        pb = session.problem_brief
        lines.append("---")
        lines.append("## 1. Problem & Novelty Brief")
        lines.append(f"- **Target Persona:** {pb.target_persona}")
        lines.append(f"- **Core Pain Point:** {pb.core_pain_point}")
        lines.append(f"- **Selected Angle:** **{pb.selected_angle.title}** — {pb.selected_angle.one_liner}")
        lines.append(f"- **Core Mechanism:** {pb.selected_angle.core_mechanism}")
        if pb.hard_constraints:
            lines.append("")
            lines.append("### Hard Constraints")
            for c in pb.hard_constraints:
                lines.append(f"- {c}")
        lines.append("")

    if session.market_report:
        mr = session.market_report
        lines.append("### Prior-Art & Clone Scan")
        lines.append(f"- **Verdict:** `{mr.saturation_verdict}` ({mr.novelty_score}/10)")
        lines.append(f"- **Differentiator Hook:** {mr.differentiator_hook}")
        if mr.pivot_reason:
            lines.append(f"- **Pivot Reason:** {mr.pivot_reason}")
        if mr.existing_projects:
            lines.append("")
            lines.append("| Project | Platform | Overlap Summary |")
            lines.append("| :--- | :--- | :--- |")
            for p in mr.existing_projects:
                lines.append(f"| [{p.name}]({p.url}) | {p.platform} | {p.overlap_summary} |")
        lines.append("")

    if session.mvp_spec:
        mvp = session.mvp_spec
        lines.append("---")
        lines.append("## 2. Time-Boxed MVP Specification")
        lines.append("### Recommended Tech Stack")
        for k, v in mvp.recommended_stack.items():
            lines.append(f"- **{k.replace('_', ' ').title()}:** {v}")
        lines.append("")
        lines.append("### Core 3 Features (In Scope)")
        for idx, feat in enumerate(mvp.core_features, 1):
            lines.append(f"{idx}. {feat}")
        lines.append("")
        lines.append("### Explicitly Cut Features (Banned for Scope Control)")
        for feat in mvp.cut_features:
            lines.append(f"- ~~{feat}~~")
        lines.append("")

        lines.append("### API Endpoints")
        lines.append("| Method | Path | Purpose |")
        lines.append("| :--- | :--- | :--- |")
        for ep in mvp.api_endpoints:
            lines.append(f"| `{ep.method}` | `{ep.path}` | {ep.purpose} |")
        lines.append("")

        lines.append("### Database Schema")
        for tbl in mvp.db_schema:
            lines.append(f"#### `{tbl.table_name}`")
            for col in tbl.columns:
                lines.append(f"- `{col}`")
        lines.append("")

        lines.append("### Repository Structure")
        lines.append("```text")
        lines.append(mvp.folder_structure)
        lines.append("```")
        lines.append("")

        lines.append("---")
        lines.append("## 3. Team Execution & Roadmap")
        for split in mvp.team_task_matrix:
            lines.append(f"### {split.member_name} — {split.role_title} ({split.estimated_hours}h)")
            for task in split.assigned_tasks:
                lines.append(f"- [ ] {task}")
        lines.append("")
        lines.append("### Sprint Milestones")
        for block in mvp.hour_by_hour_roadmap:
            lines.append(f"- {block}")
        lines.append("")

    if session.pitch_blueprint:
        pitch = session.pitch_blueprint
        lines.append("---")
        lines.append("## 4. Pitch & Judge Defense")
        lines.append(f"**Tagline:** *{pitch.tagline}*")
        lines.append("")
        lines.append("### 30-Second Elevator Pitch")
        lines.append(f"> {pitch.elevator_pitch_30s}")
        lines.append("")
        lines.append("### 3-Minute Live Demo Script")
        for seg in pitch.demo_script_3min:
            lines.append(f"#### [{seg.timestamp}] {seg.section_title}")
            lines.append(f"- **Spoken:** {seg.spoken_script}")
            lines.append(f"- **On Screen:** {seg.on_screen_action}")
        lines.append("")
        lines.append("### Judging Rubric Alignment")
        for criterion, detail in pitch.judging_rubric_alignment.items():
            lines.append(f"- **{criterion}:** {detail}")
        lines.append("")
        lines.append("### Adversarial Judge Q&A Prep")
        for idx, qa in enumerate(pitch.judge_qa_prep, 1):
            lines.append(f"**Q{idx}: {qa.tough_question}**")
            lines.append(f"- *Judge Intent:* {qa.judge_intent}")
            lines.append(f"- *Winning Answer:* {qa.winning_answer}")
            lines.append("")

    return "\n".join(lines)
