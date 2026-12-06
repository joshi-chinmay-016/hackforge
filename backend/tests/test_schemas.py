"""Unit tests for HackForge Pydantic schemas and API validation rules."""

import pytest
from pydantic import ValidationError

from app.schemas import (
    APIEndpoint,
    DatabaseTable,
    JudgeQA,
    MVPSpec,
    MarketScanReport,
    PitchBlueprint,
    PitchSegment,
    TeamTaskSplit,
    ValidateSessionRequest,
)


def test_mvp_spec_enforces_rule_of_three():
    """MVPSpec must reject more than 3 core features."""
    with pytest.raises(ValidationError):
        MVPSpec(
            recommended_stack={"frontend": "Streamlit", "backend": "FastAPI"},
            core_features=["F1", "F2", "F3", "F4"],
            cut_features=["OAuth"],
            api_endpoints=[
                APIEndpoint(
                    method="GET",
                    path="/health",
                    purpose="Check status",
                    request_payload="None",
                    response_payload="{ok: true}",
                )
            ],
            db_schema=[DatabaseTable(table_name="items", columns=["id (TEXT)"])],
            folder_structure="app/",
            team_task_matrix=[
                TeamTaskSplit(
                    member_name="Rohan",
                    role_title="Backend",
                    assigned_tasks=["Build API"],
                    estimated_hours=8,
                )
            ],
            hour_by_hour_roadmap=["Hours 0-6: Setup"],
        )


def test_market_report_novelty_bounds():
    """Novelty score must stay within 1..10."""
    with pytest.raises(ValidationError):
        MarketScanReport(
            existing_projects=[],
            novelty_score=11,
            saturation_verdict="PASS",
            differentiator_hook="Unique workflow",
        )

    with pytest.raises(ValidationError):
        MarketScanReport(
            existing_projects=[],
            novelty_score=0,
            saturation_verdict="PIVOT",
            differentiator_hook="Needs pivot",
        )


def test_pitch_blueprint_requires_exact_five_qas():
    """PitchBlueprint must enforce exactly 5 adversarial Judge Q&As."""
    qa = JudgeQA(
        tough_question="Why?",
        judge_intent="Depth check",
        winning_answer="Because.",
    )
    seg = PitchSegment(
        timestamp="0:00 - 0:30",
        section_title="Hook",
        spoken_script="Opening hook.",
        on_screen_action="Show home view.",
    )

    with pytest.raises(ValidationError):
        PitchBlueprint(
            tagline="Ship fast.",
            elevator_pitch_30s="Short pitch.",
            demo_script_3min=[seg],
            judging_rubric_alignment={"Innovation": "High"},
            judge_qa_prep=[qa, qa, qa, qa],
        )


def test_validate_session_request_constraints():
    """ValidateSessionRequest enforces allowed duration and min problem length."""
    with pytest.raises(ValidationError):
        ValidateSessionRequest(
            problem_statement="Too short",
            duration_hours=24,
            team_members=[{"name": "Aarav", "skills": "Python"}],
        )

    with pytest.raises(ValidationError):
        ValidateSessionRequest(
            problem_statement="Build a real-time clinic slot backfill system using AI.",
            duration_hours=100,
            team_members=[{"name": "Aarav", "skills": "Python"}],
        )
