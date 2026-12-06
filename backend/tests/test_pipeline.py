"""Integration tests for FastAPI endpoints, SSE streaming, Markdown export, and cyclic graph."""

import asyncio
import json
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.database import init_db
from app.graph import build_validation_graph
from app.main import app
from app.schemas import (
    APIEndpoint,
    DatabaseTable,
    ExistingProject,
    JudgeQA,
    MVPSpec,
    MarketScanReport,
    PitchBlueprint,
    PitchSegment,
    ProblemBrief,
    SolutionAngle,
    TeamTaskSplit,
)


@pytest.mark.asyncio
async def test_api_end_to_end_demo_pipeline_and_export():
    """Verify full FastAPI flow: validate -> SSE stream -> session detail -> export -> delete."""
    await init_db()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        health = await client.get("/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        # Missing key in autonomous mode returns clear 400 when server has no key
        if not health.json()["has_google_key"]:
            bad = await client.post(
                "/api/v1/sessions/validate",
                json={
                    "problem_statement": "Build an AI tool that helps clinics reduce patient no-shows.",
                    "duration_hours": 24,
                    "team_members": [{"name": "Rohan", "skills": "Python, FastAPI"}],
                    "execution_mode": "autonomous",
                },
            )
            assert bad.status_code == 400

        # Run full Showcase Simulation end-to-end
        res = await client.post(
            "/api/v1/sessions/validate",
            json={
                "problem_statement": "Build an AI tool that helps clinics reduce patient no-shows.",
                "duration_hours": 24,
                "team_members": [
                    {"name": "Rohan", "skills": "Python, FastAPI"},
                    {"name": "Sneha", "skills": "React, UI"},
                ],
                "execution_mode": "demo",
            },
        )
        assert res.status_code == 202
        session_id = res.json()["session_id"]

        # Consume SSE stream until pipeline_completed
        events_seen = []
        async with client.stream("GET", f"/api/v1/sessions/{session_id}/stream") as stream:
            assert stream.status_code == 200
            async for line in stream.aiter_lines():
                if line.startswith("event:"):
                    events_seen.append(line[6:].strip())

        assert "node_started" in events_seen
        assert "pivot_triggered" in events_seen
        assert "pipeline_completed" in events_seen

        # Fetch persisted session
        detail_res = await client.get(f"/api/v1/sessions/{session_id}")
        assert detail_res.status_code == 200
        detail = detail_res.json()
        assert detail["status"] == "COMPLETED"
        assert detail["pivot_count"] == 1
        assert detail["novelty_score"] == 8
        assert len(detail["mvp_spec"]["core_features"]) == 3
        assert len(detail["pitch_blueprint"]["judge_qa_prep"]) == 5

        # Export Markdown
        md_res = await client.get(f"/api/v1/sessions/{session_id}/export/markdown")
        assert md_res.status_code == 200
        assert "SlotPulse" in md_res.text
        assert "Adversarial Judge Q&A Prep" in md_res.text

        # Delete cleanup
        del_res = await client.delete(f"/api/v1/sessions/{session_id}")
        assert del_res.status_code == 204


@pytest.mark.asyncio
async def test_langgraph_cyclic_pivot_execution_with_mocked_llm():
    """Verify LangGraph routes Market Scanner -> Problem Deconstructor once then proceeds."""
    angle_1 = SolutionAngle(
        title="Generic AI Resume Helper",
        one_liner="Tailors resumes using LLMs.",
        core_mechanism="Prompts LLM with resume and JD.",
        search_queries=["ai resume builder site:github.com"],
    )
    angle_2 = SolutionAngle(
        title="GitCommit-Verified Skill Graph",
        one_liner="Verifies engineering claims directly from commit AST diffs.",
        core_mechanism="Analyzes real repo PR complexity rather than static PDF text.",
        search_queries=["ast commit skill verifier site:github.com"],
    )

    brief_1 = ProblemBrief(
        target_persona="Job seekers",
        core_pain_point="Tailoring resumes takes hours.",
        hard_constraints=["24h sprint"],
        selected_angle=angle_1,
        alternative_angles=[angle_2],
    )
    brief_2 = ProblemBrief(
        target_persona="Technical recruiters",
        core_pain_point="Resumes exaggerate backend ownership.",
        hard_constraints=["24h sprint"],
        selected_angle=angle_2,
        alternative_angles=[],
    )

    scan_1 = MarketScanReport(
        existing_projects=[
            ExistingProject(
                name="ai-resume-wrapper",
                url="https://github.com/example/resume-ai",
                platform="GitHub",
                overlap_summary="Exact LLM resume builder.",
            )
        ],
        novelty_score=2,
        saturation_verdict="PIVOT",
        differentiator_hook="Needs technical verification.",
        pivot_reason="Hundreds of LLM resume wrappers exist.",
    )
    scan_2 = MarketScanReport(
        existing_projects=[],
        novelty_score=8,
        saturation_verdict="PASS",
        differentiator_hook="AST-level git commit ownership scoring",
    )

    mvp = MVPSpec(
        recommended_stack={"frontend": "Streamlit", "backend": "FastAPI", "database": "SQLite", "ai_tools": "Gemini"},
        core_features=["AST Diff Parser", "Claim Verification Score", "Recruiter Evidence Card"],
        cut_features=["OAuth Login", "Billing"],
        api_endpoints=[
            APIEndpoint(
                method="POST",
                path="/verify",
                purpose="Verify repo",
                request_payload="{repo_url}",
                response_payload="{score}",
            )
        ],
        db_schema=[DatabaseTable(table_name="verifications", columns=["id (TEXT PK)"])],
        folder_structure="app/main.py",
        team_task_matrix=[
            TeamTaskSplit(
                member_name="Aarav",
                role_title="Lead",
                assigned_tasks=["Build AST analyzer"],
                estimated_hours=10,
            )
        ],
        hour_by_hour_roadmap=["0-8h: Core parser"],
    )

    seg = PitchSegment(
        timestamp="0:00 - 3:00",
        section_title="Demo",
        spoken_script="Watch AST verification.",
        on_screen_action="Run verify.",
    )
    qa = JudgeQA(tough_question="Q?", judge_intent="Test", winning_answer="A.")
    pitch = PitchBlueprint(
        tagline="Proof over PDF claims.",
        elevator_pitch_30s="Verify candidate repos in 10 seconds.",
        demo_script_3min=[seg],
        judging_rubric_alignment={"Innovation": "High", "Execution": "Solid", "Impact": "Clear", "Presentation": "Crisp"},
        judge_qa_prep=[qa, qa, qa, qa, qa],
    )

    structured_side_effects = [
        (brief_1, 100, 100),
        (scan_1, 100, 80),
        (brief_2, 120, 110),
        (scan_2, 100, 80),
        (mvp, 200, 300),
        (pitch, 150, 250),
    ]

    from app.tools import SearchResultItem

    mock_search = AsyncMock(
        return_value=(
            [
                SearchResultItem(
                    source_id="SOURCE_1",
                    title="resume-ai",
                    url="https://github.com/example/resume-ai",
                    platform="GitHub",
                    snippet="AI resume builder",
                )
            ],
            "tavily",
        )
    )

    with (
        patch("app.nodes._invoke_structured", new=AsyncMock(side_effect=structured_side_effects)),
        patch("app.nodes.search_prior_art", new=mock_search),
    ):
        graph = build_validation_graph()
        final_state = await graph.ainvoke(
            {
                "session_id": "test-cyclic",
                "problem_statement": "Build an AI tool for technical hiring and resumes.",
                "hackathon_duration_hours": 24,
                "team_members": [{"name": "Aarav", "skills": "Python, FastAPI"}],
                "pivot_count": 0,
                "rejected_angles": [],
                "total_tokens_used": 0,
            },
            config={"configurable": {"google_api_key": "test-key", "tavily_api_key": "test-tvly"}},
        )

    assert final_state["pivot_count"] == 1
    assert len(final_state["rejected_angles"]) == 1
    assert final_state["problem_brief"]["selected_angle"]["title"] == "GitCommit-Verified Skill Graph"
    assert final_state["market_report"]["novelty_score"] == 8
    assert final_state["mvp_spec"]["core_features"][0] == "AST Diff Parser"
