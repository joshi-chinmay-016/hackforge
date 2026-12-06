"""LangGraph agent node implementations for HackForge."""

from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Optional, Type, TypeVar

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.config import get_settings
from app.prompts import (
    MARKET_SCANNER_SYSTEM,
    MVP_ARCHITECT_SYSTEM,
    PITCH_COACH_SYSTEM,
    PROBLEM_DECONSTRUCTOR_SYSTEM,
)
from app.schemas import MVPSpec, MarketScanReport, PitchBlueprint, ProblemBrief
from app.tools import format_sources_for_prompt, sanitize_market_report_urls, search_prior_art

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

EventEmitter = Callable[[str, dict[str, Any]], Coroutine[Any, Any, None]]


async def _emit(config: RunnableConfig, event_type: str, payload: dict[str, Any]) -> None:
    emitter: Optional[EventEmitter] = config.get("configurable", {}).get("emitter")
    if emitter is not None:
        await emitter(event_type, payload)


def _extract_tokens(raw_msg: Any) -> tuple[int, int]:
    """Extract (input_tokens, output_tokens) from LangChain AIMessage usage metadata."""
    usage = getattr(raw_msg, "usage_metadata", None) or {}
    if isinstance(usage, dict):
        return int(usage.get("input_tokens", 0)), int(usage.get("output_tokens", 0))
    return 0, 0


async def _invoke_structured(
    *,
    model_name: str,
    temperature: float,
    schema_cls: Type[T],
    system_prompt: str,
    user_prompt: str,
    api_key: str,
) -> tuple[T, int, int]:
    """Invoke Gemini with strict Pydantic structured output and automatic retry."""
    if not api_key:
        raise RuntimeError(
            "GOOGLE_API_KEY is not configured. Add it to .env or provide an API key in Studio Settings."
        )

    llm = ChatGoogleGenerativeAI(
        model=model_name,
        temperature=temperature,
        google_api_key=api_key,
        max_retries=2,
    )
    structured_llm = llm.with_structured_output(schema_cls, include_raw=True).with_retry(
        stop_after_attempt=2
    )
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    result = await structured_llm.ainvoke(messages)

    if isinstance(result, dict) and "parsed" in result:
        parsed = result["parsed"]
        if parsed is None:
            parsing_err = result.get("parsing_error")
            raise ValueError(f"Structured output parsing failed: {parsing_err}")
        in_tok, out_tok = _extract_tokens(result.get("raw"))
        return parsed, in_tok, out_tok

    return result, 0, 0


async def node_problem_deconstructor(
    state: dict[str, Any], config: RunnableConfig
) -> dict[str, Any]:
    """Agent 1: Deconstructs theme into persona, pain point, constraints, and solution angle."""
    settings = get_settings()
    cfg = config.get("configurable", {})
    api_key = cfg.get("google_api_key") or settings.google_api_key
    attempt = state.get("pivot_count", 0) + 1
    started_at = datetime.now(timezone.utc)
    t0 = time.perf_counter()

    await _emit(
        config,
        "node_started",
        {
            "node": "problem_deconstructor",
            "attempt": attempt,
            "message": (
                "Re-framing problem statement with a fresh differentiator..."
                if attempt > 1
                else "Deconstructing problem statement, target persona, and team skills..."
            ),
        },
    )

    rejected = state.get("rejected_angles") or []
    team_str = json.dumps(state.get("team_members", []), indent=2)
    constraints = state.get("custom_constraints") or "None specified"

    user_prompt = (
        f"<user_problem_statement>\n{state['problem_statement']}\n</user_problem_statement>\n\n"
        f"<hackathon_duration_hours>{state['hackathon_duration_hours']}</hackathon_duration_hours>\n\n"
        f"<team_members>\n{team_str}\n</team_members>\n\n"
        f"<custom_constraints>\n{constraints}\n</custom_constraints>\n\n"
        f"<rejected_angles>\n{json.dumps(rejected, indent=2)}\n</rejected_angles>"
    )

    try:
        brief, in_tok, out_tok = await _invoke_structured(
            model_name=settings.gemini_flash_model,
            temperature=0.4,
            schema_cls=ProblemBrief,
            system_prompt=PROBLEM_DECONSTRUCTOR_SYSTEM,
            user_prompt=user_prompt,
            api_key=api_key,
        )
        latency_ms = int((time.perf_counter() - t0) * 1000)
        brief_dict = brief.model_dump()

        await _emit(
            config,
            "node_completed",
            {
                "node": "problem_deconstructor",
                "attempt": attempt,
                "latency_ms": latency_ms,
                "model": settings.gemini_flash_model,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "started_at": started_at.isoformat(),
                "data": brief_dict,
            },
        )

        return {
            "problem_brief": brief_dict,
            "current_step": "problem_deconstructor",
            "total_tokens_used": state.get("total_tokens_used", 0) + in_tok + out_tok,
        }
    except Exception as exc:
        await _emit(
            config,
            "node_error",
            {"node": "problem_deconstructor", "error": str(exc)},
        )
        raise


async def node_market_scanner(
    state: dict[str, Any], config: RunnableConfig
) -> dict[str, Any]:
    """Agent 2: Searches GitHub/Devpost/ProductHunt and scores novelty."""
    settings = get_settings()
    cfg = config.get("configurable", {})
    google_key = cfg.get("google_api_key") or settings.google_api_key
    tavily_key = cfg.get("tavily_api_key") or settings.tavily_api_key

    brief = state["problem_brief"]
    angle = brief["selected_angle"]
    attempt = state.get("pivot_count", 0) + 1
    started_at = datetime.now(timezone.utc)
    t0 = time.perf_counter()

    await _emit(
        config,
        "node_started",
        {
            "node": "market_scanner",
            "attempt": attempt,
            "message": f"Scanning GitHub, Devpost & web prior art for '{angle['title']}'...",
        },
    )

    search_results, provider = await search_prior_art(
        queries=angle.get("search_queries", [angle["title"]]),
        tavily_api_key=tavily_key,
    )

    await _emit(
        config,
        "search_completed",
        {
            "node": "market_scanner",
            "provider": provider,
            "results_count": len(search_results),
            "message": f"Retrieved {len(search_results)} live sources via {provider.title()}. Evaluating novelty...",
        },
    )

    sources_block = format_sources_for_prompt(search_results)
    user_prompt = (
        f"Proposed Project Title: {angle['title']}\n"
        f"One-Liner: {angle['one_liner']}\n"
        f"Core Mechanism: {angle['core_mechanism']}\n"
        f"Target Persona: {brief['target_persona']}\n"
        f"Core Pain Point: {brief['core_pain_point']}\n\n"
        f"Live Prior-Art Sources:\n{sources_block}"
    )

    try:
        raw_report, in_tok, out_tok = await _invoke_structured(
            model_name=settings.gemini_flash_model,
            temperature=0.1,
            schema_cls=MarketScanReport,
            system_prompt=MARKET_SCANNER_SYSTEM,
            user_prompt=user_prompt,
            api_key=google_key,
        )

        # Guardrail: prune any hallucinated URLs not in retrieved search results
        clean_report = sanitize_market_report_urls(
            raw_report, [item.url for item in search_results]
        )

        pivots = state.get("pivot_count", 0)
        will_pivot = clean_report.novelty_score < 5 and pivots < 2
        final_verdict = "PIVOT" if will_pivot else "PASS"
        clean_report = clean_report.model_copy(update={"saturation_verdict": final_verdict})
        report_dict = clean_report.model_dump()

        latency_ms = int((time.perf_counter() - t0) * 1000)

        await _emit(
            config,
            "node_completed",
            {
                "node": "market_scanner",
                "attempt": attempt,
                "latency_ms": latency_ms,
                "model": settings.gemini_flash_model,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "started_at": started_at.isoformat(),
                "provider": provider,
                "data": report_dict,
            },
        )

        update_payload: dict[str, Any] = {
            "market_report": report_dict,
            "current_step": "market_scanner",
            "total_tokens_used": state.get("total_tokens_used", 0) + in_tok + out_tok,
        }

        if will_pivot:
            reason = clean_report.pivot_reason or "High overlap with existing repositories."
            await _emit(
                config,
                "pivot_triggered",
                {
                    "novelty_score": clean_report.novelty_score,
                    "pivot_number": pivots + 1,
                    "rejected_title": angle["title"],
                    "reason": reason,
                },
            )
            update_payload["pivot_count"] = pivots + 1
            update_payload["rejected_angles"] = [f"{angle['title']} — {reason}"]

        return update_payload
    except Exception as exc:
        await _emit(config, "node_error", {"node": "market_scanner", "error": str(exc)})
        raise


async def node_mvp_architect(
    state: dict[str, Any], config: RunnableConfig
) -> dict[str, Any]:
    """Agent 3: Designs the time-boxed MVP architecture, schema, endpoints, and task split."""
    settings = get_settings()
    cfg = config.get("configurable", {})
    api_key = cfg.get("google_api_key") or settings.google_api_key
    started_at = datetime.now(timezone.utc)
    t0 = time.perf_counter()

    await _emit(
        config,
        "node_started",
        {
            "node": "mvp_architect",
            "attempt": 1,
            "message": "Architecting time-boxed MVP, API routes, DB schema, and team task matrix...",
        },
    )

    brief = state["problem_brief"]
    report = state["market_report"]
    override_note = state.get("override_instruction") or ""
    override_block = (
        f"\n<override_instruction>\n{override_note}\n</override_instruction>"
        if override_note
        else ""
    )

    user_prompt = (
        f"Hackathon Duration: {state['hackathon_duration_hours']} hours\n"
        f"Team Members:\n{json.dumps(state['team_members'], indent=2)}\n"
        f"Custom Constraints: {state.get('custom_constraints') or 'None'}\n\n"
        f"Validated Problem Brief:\n{json.dumps(brief, indent=2)}\n\n"
        f"Market Differentiator Hook: {report['differentiator_hook']}\n"
        f"Novelty Score: {report['novelty_score']}/10"
        f"{override_block}"
    )

    model_choice = settings.gemini_pro_model
    try:
        try:
            spec, in_tok, out_tok = await _invoke_structured(
                model_name=model_choice,
                temperature=0.2,
                schema_cls=MVPSpec,
                system_prompt=MVP_ARCHITECT_SYSTEM,
                user_prompt=user_prompt,
                api_key=api_key,
            )
        except Exception as pro_exc:
            logger.warning(
                "MVP Architect model %s failed (%s); falling back to %s.",
                model_choice,
                pro_exc,
                settings.gemini_flash_model,
            )
            model_choice = settings.gemini_flash_model
            spec, in_tok, out_tok = await _invoke_structured(
                model_name=model_choice,
                temperature=0.2,
                schema_cls=MVPSpec,
                system_prompt=MVP_ARCHITECT_SYSTEM,
                user_prompt=user_prompt,
                api_key=api_key,
            )

        latency_ms = int((time.perf_counter() - t0) * 1000)
        spec_dict = spec.model_dump()

        await _emit(
            config,
            "node_completed",
            {
                "node": "mvp_architect",
                "attempt": 1,
                "latency_ms": latency_ms,
                "model": model_choice,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "started_at": started_at.isoformat(),
                "data": spec_dict,
            },
        )

        return {
            "mvp_spec": spec_dict,
            "current_step": "mvp_architect",
            "total_tokens_used": state.get("total_tokens_used", 0) + in_tok + out_tok,
        }
    except Exception as exc:
        await _emit(config, "node_error", {"node": "mvp_architect", "error": str(exc)})
        raise


async def node_pitch_coach(
    state: dict[str, Any], config: RunnableConfig
) -> dict[str, Any]:
    """Agent 4: Generates 3-minute demo script, rubric alignment, and 5 tough judge Q&As."""
    settings = get_settings()
    cfg = config.get("configurable", {})
    api_key = cfg.get("google_api_key") or settings.google_api_key
    started_at = datetime.now(timezone.utc)
    t0 = time.perf_counter()

    await _emit(
        config,
        "node_started",
        {
            "node": "pitch_coach",
            "attempt": 1,
            "message": "Crafting 3-minute live demo choreography and adversarial judge Q&A...",
        },
    )

    override_note = state.get("override_instruction") or ""
    override_block = (
        f"\n<override_instruction>\n{override_note}\n</override_instruction>"
        if override_note
        else ""
    )

    user_prompt = (
        f"Problem Brief:\n{json.dumps(state['problem_brief'], indent=2)}\n\n"
        f"Market Scan & Differentiator:\n{json.dumps(state['market_report'], indent=2)}\n\n"
        f"MVP Architecture:\n{json.dumps(state['mvp_spec'], indent=2)}"
        f"{override_block}"
    )

    try:
        pitch, in_tok, out_tok = await _invoke_structured(
            model_name=settings.gemini_flash_model,
            temperature=0.5,
            schema_cls=PitchBlueprint,
            system_prompt=PITCH_COACH_SYSTEM,
            user_prompt=user_prompt,
            api_key=api_key,
        )
        latency_ms = int((time.perf_counter() - t0) * 1000)
        pitch_dict = pitch.model_dump()

        await _emit(
            config,
            "node_completed",
            {
                "node": "pitch_coach",
                "attempt": 1,
                "latency_ms": latency_ms,
                "model": settings.gemini_flash_model,
                "input_tokens": in_tok,
                "output_tokens": out_tok,
                "started_at": started_at.isoformat(),
                "data": pitch_dict,
            },
        )

        return {
            "pitch_blueprint": pitch_dict,
            "current_step": "pitch_coach",
            "total_tokens_used": state.get("total_tokens_used", 0) + in_tok + out_tok,
        }
    except Exception as exc:
        await _emit(config, "node_error", {"node": "pitch_coach", "error": str(exc)})
        raise
