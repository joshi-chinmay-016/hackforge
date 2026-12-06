"""LangGraph stateful directed cyclic graph (DCG) for HackForge."""

from __future__ import annotations

import operator
from typing import Annotated, Any, Optional, TypedDict

from langgraph.graph import END, START, StateGraph

from app.nodes import (
    node_market_scanner,
    node_mvp_architect,
    node_pitch_coach,
    node_problem_deconstructor,
)


class GraphState(TypedDict, total=False):
    """Shared state passed across the HackForge multi-agent workflow."""

    session_id: str
    problem_statement: str
    hackathon_duration_hours: int
    team_members: list[dict[str, str]]
    custom_constraints: Optional[str]
    override_instruction: Optional[str]

    pivot_count: int
    rejected_angles: Annotated[list[str], operator.add]
    current_step: str
    error_message: Optional[str]
    total_tokens_used: int

    problem_brief: Optional[dict[str, Any]]
    market_report: Optional[dict[str, Any]]
    mvp_spec: Optional[dict[str, Any]]
    pitch_blueprint: Optional[dict[str, Any]]


def should_pivot_router(state: GraphState) -> str:
    """Route back to Problem Deconstructor when novelty < 5 and pivots < 2."""
    report = state.get("market_report") or {}
    novelty = report.get("novelty_score", 10)
    pivots = state.get("pivot_count", 0)
    verdict = report.get("saturation_verdict")

    if verdict == "PASS":
        return "proceed_to_architecture"
    if verdict == "PIVOT" and pivots <= 2:
        return "pivot_back_to_ideation"
    if novelty < 5 and pivots < 2:
        return "pivot_back_to_ideation"
    return "proceed_to_architecture"


def build_validation_graph(checkpointer: Any = None):
    """Compile the 4-agent cyclic StateGraph with optional LangGraph checkpointer."""
    builder = StateGraph(GraphState)

    builder.add_node("problem_deconstructor", node_problem_deconstructor)
    builder.add_node("market_scanner", node_market_scanner)
    builder.add_node("mvp_architect", node_mvp_architect)
    builder.add_node("pitch_coach", node_pitch_coach)

    builder.add_edge(START, "problem_deconstructor")
    builder.add_edge("problem_deconstructor", "market_scanner")
    builder.add_conditional_edges(
        "market_scanner",
        should_pivot_router,
        {
            "pivot_back_to_ideation": "problem_deconstructor",
            "proceed_to_architecture": "mvp_architect",
        },
    )
    builder.add_edge("mvp_architect", "pitch_coach")
    builder.add_edge("pitch_coach", END)

    return builder.compile(checkpointer=checkpointer)
