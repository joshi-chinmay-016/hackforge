"""Pydantic schemas for LangGraph agent contracts and FastAPI endpoints."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Agent 1: Problem Deconstructor Schemas
# ---------------------------------------------------------------------------
class SolutionAngle(BaseModel):
    """A concrete, buildable hackathon solution concept."""

    title: str = Field(description="Concise, punchy project title")
    one_liner: str = Field(description="Value proposition in under 20 words")
    core_mechanism: str = Field(description="How the software actually solves the problem")
    search_queries: list[str] = Field(
        min_length=1,
        max_length=4,
        description="3 targeted queries to find GitHub/Devpost clones",
    )


class ProblemBrief(BaseModel):
    """Structured deconstruction of a hackathon theme or problem statement."""

    target_persona: str = Field(description="Specific end-user experiencing the pain")
    core_pain_point: str = Field(description="Quantifiable or acute friction point")
    hard_constraints: list[str] = Field(description="Technical/time constraints given team skills")
    selected_angle: SolutionAngle = Field(description="The strongest, most buildable solution angle")
    alternative_angles: list[SolutionAngle] = Field(
        default_factory=list,
        description="2 backup angles",
    )


# ---------------------------------------------------------------------------
# Agent 2: Market & Clone Scanner Schemas
# ---------------------------------------------------------------------------
class ExistingProject(BaseModel):
    """An existing open-source repo, Devpost project, or commercial product."""

    name: str
    url: str
    platform: str = Field(description="GitHub, Devpost, ProductHunt, or Commercial")
    overlap_summary: str = Field(description="What this existing project already does")


class MarketScanReport(BaseModel):
    """Competitive prior-art scan and novelty verdict."""

    existing_projects: list[ExistingProject] = Field(default_factory=list)
    novelty_score: int = Field(ge=1, le=10, description="1=Total Clone, 10=Highly Novel")
    saturation_verdict: Literal["PASS", "PIVOT"]
    differentiator_hook: str = Field(
        description="Exact feature or angle that separates this from clones"
    )
    pivot_reason: Optional[str] = Field(
        default=None,
        description="If PIVOT, explain why the angle is too saturated",
    )


# ---------------------------------------------------------------------------
# Agent 3: MVP Architect Schemas
# ---------------------------------------------------------------------------
class APIEndpoint(BaseModel):
    """Minimal REST endpoint specification for the hackathon MVP."""

    method: Literal["GET", "POST", "PUT", "DELETE"]
    path: str
    purpose: str
    request_payload: str
    response_payload: str


class DatabaseTable(BaseModel):
    """Database table contract for the MVP."""

    table_name: str
    columns: list[str] = Field(description="Format: 'column_name (TYPE) - description'")


class TeamTaskSplit(BaseModel):
    """Per-member ownership and hour allocation."""

    member_name: str
    role_title: str
    assigned_tasks: list[str]
    estimated_hours: int = Field(ge=1)


class MVPSpec(BaseModel):
    """Time-boxed 24-to-48-hour software architecture specification."""

    recommended_stack: dict[str, str] = Field(
        description="Keys: frontend, backend, database, ai_tools"
    )
    core_features: list[str] = Field(
        min_length=1,
        max_length=3,
        description="Strictly max 3 features for the MVP",
    )
    cut_features: list[str] = Field(
        description="Features explicitly banned (e.g., Auth, Admin Panel) to save time"
    )
    api_endpoints: list[APIEndpoint]
    db_schema: list[DatabaseTable]
    folder_structure: str = Field(description="ASCII directory tree for the repository")
    team_task_matrix: list[TeamTaskSplit]
    hour_by_hour_roadmap: list[str] = Field(
        description="Milestones broken into time blocks"
    )


# ---------------------------------------------------------------------------
# Agent 4: Pitch & Demo Coach Schemas
# ---------------------------------------------------------------------------
class PitchSegment(BaseModel):
    """A timed segment of the 3-minute live demo script."""

    timestamp: str = Field(description="e.g., '0:00 - 0:30'")
    section_title: str
    spoken_script: str
    on_screen_action: str = Field(description="Exact UI clicks or terminal output to show")


class JudgeQA(BaseModel):
    """Adversarial judge question and winning technical response."""

    tough_question: str
    judge_intent: str = Field(description="What the judge is actually testing")
    winning_answer: str


class PitchBlueprint(BaseModel):
    """Judge-ready pitch script, rubric alignment, and Q&A defense guide."""

    tagline: str
    elevator_pitch_30s: str
    demo_script_3min: list[PitchSegment]
    judging_rubric_alignment: dict[str, str] = Field(
        description="Innovation, Execution, Impact, Presentation"
    )
    judge_qa_prep: list[JudgeQA] = Field(min_length=5, max_length=5)


# ---------------------------------------------------------------------------
# API Request / Response Contracts
# ---------------------------------------------------------------------------
class TeamMemberInput(BaseModel):
    """A hackathon team member and their technical skills."""

    name: str = Field(min_length=1, max_length=60)
    skills: str = Field(min_length=1, max_length=300)


class ValidateSessionRequest(BaseModel):
    """Request payload for starting a new HackForge validation run."""

    problem_statement: str = Field(min_length=20, max_length=5000)
    duration_hours: int = Field(default=24)
    team_members: list[TeamMemberInput] = Field(min_length=1, max_length=6)
    custom_constraints: Optional[str] = Field(default=None, max_length=1000)
    execution_mode: Literal["autonomous", "demo"] = Field(default="autonomous")
    google_api_key_override: Optional[str] = Field(default=None, max_length=200)
    tavily_api_key_override: Optional[str] = Field(default=None, max_length=200)

    @field_validator("duration_hours")
    @classmethod
    def validate_duration(cls, v: int) -> int:
        allowed = {12, 24, 36, 48, 72}
        if v not in allowed:
            raise ValueError(f"duration_hours must be one of {sorted(allowed)}")
        return v


class ValidateSessionResponse(BaseModel):
    """202 Accepted response for async validation startup."""

    session_id: str
    status: str
    stream_url: str


class RerunNodeRequest(BaseModel):
    """Targeted regeneration payload for an existing session."""

    target_node: Literal["mvp_architect", "pitch_coach"]
    override_instruction: str = Field(min_length=5, max_length=1000)
    google_api_key_override: Optional[str] = Field(default=None, max_length=200)


class AgentLogItem(BaseModel):
    """Telemetry record for a single agent node execution."""

    node_name: str
    attempt_number: int
    started_at: datetime
    completed_at: Optional[datetime] = None
    latency_ms: Optional[int] = None
    model_used: Optional[str] = None
    input_tokens: int = 0
    output_tokens: int = 0
    status: str
    error_detail: Optional[str] = None


class SessionSummary(BaseModel):
    """Compact session summary for sidebar history."""

    id: str
    title: Optional[str] = None
    status: str
    novelty_score: Optional[int] = None
    pivot_count: int = 0
    duration_hours: int
    execution_time_ms: Optional[int] = None
    created_at: datetime


class SessionDetail(BaseModel):
    """Full persisted HackForge War Room dossier."""

    id: str
    created_at: datetime
    updated_at: datetime
    title: Optional[str] = None
    problem_statement: str
    duration_hours: int
    team_members: list[TeamMemberInput]
    custom_constraints: Optional[str] = None
    status: str
    pivot_count: int = 0
    novelty_score: Optional[int] = None
    problem_brief: Optional[ProblemBrief] = None
    market_report: Optional[MarketScanReport] = None
    mvp_spec: Optional[MVPSpec] = None
    pitch_blueprint: Optional[PitchBlueprint] = None
    total_tokens_used: int = 0
    execution_time_ms: Optional[int] = None
    error_message: Optional[str] = None
    logs: list[AgentLogItem] = Field(default_factory=list)
