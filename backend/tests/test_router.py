"""Unit tests for LangGraph conditional routing and URL anti-hallucination guardrails."""

from app.graph import should_pivot_router
from app.schemas import ExistingProject, MarketScanReport
from app.tools import sanitize_market_report_urls


def test_router_pivots_on_low_novelty_first_attempt():
    state = {"market_report": {"novelty_score": 3}, "pivot_count": 0}
    assert should_pivot_router(state) == "pivot_back_to_ideation"


def test_router_stops_pivoting_at_max_retries():
    state = {"market_report": {"novelty_score": 3}, "pivot_count": 2}
    assert should_pivot_router(state) == "proceed_to_architecture"


def test_router_proceeds_on_high_novelty():
    state = {"market_report": {"novelty_score": 7}, "pivot_count": 0}
    assert should_pivot_router(state) == "proceed_to_architecture"


def test_router_respects_explicit_pivot_verdict_and_cap():
    state_pivot = {
        "market_report": {"novelty_score": 4, "saturation_verdict": "PIVOT"},
        "pivot_count": 1,
    }
    assert should_pivot_router(state_pivot) == "pivot_back_to_ideation"

    state_pass = {
        "market_report": {"novelty_score": 4, "saturation_verdict": "PASS"},
        "pivot_count": 2,
    }
    assert should_pivot_router(state_pass) == "proceed_to_architecture"


def test_url_sanitizer_prunes_hallucinated_urls():
    report = MarketScanReport(
        existing_projects=[
            ExistingProject(
                name="Real Repo",
                url="https://github.com/org/real-repo",
                platform="GitHub",
                overlap_summary="Matches search output.",
            ),
            ExistingProject(
                name="Hallucinated Repo",
                url="https://github.com/fake/invented-by-llm",
                platform="GitHub",
                overlap_summary="Never returned by Tavily.",
            ),
        ],
        novelty_score=7,
        saturation_verdict="PASS",
        differentiator_hook="Atomic cascade lock",
    )

    cleaned = sanitize_market_report_urls(
        report, allowed_urls=["https://github.com/org/real-repo/"]
    )
    assert len(cleaned.existing_projects) == 1
    assert cleaned.existing_projects[0].name == "Real Repo"
