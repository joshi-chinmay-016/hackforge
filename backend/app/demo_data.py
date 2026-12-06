"""Deterministic showcase simulation runner for testing HackForge UI without external API keys."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine

EventEmitter = Callable[[str, dict[str, Any]], Coroutine[Any, Any, None]]


async def run_showcase_simulation(
    *,
    problem_statement: str,
    duration_hours: int,
    team_members: list[dict[str, str]],
    emitter: EventEmitter,
) -> dict[str, Any]:
    """Simulate a realistic 4-agent validation run with 1 automatic clone-detection pivot."""
    t_names = [m["name"] for m in team_members] or ["Lead Builder"]
    first = t_names[0]
    second = t_names[1] if len(t_names) > 1 else first
    third = t_names[2] if len(t_names) > 2 else second

    # Attempt 1: Problem Deconstructor
    s1 = datetime.now(timezone.utc)
    await emitter(
        "node_started",
        {
            "node": "problem_deconstructor",
            "attempt": 1,
            "message": "Deconstructing problem statement, target persona, and team skills...",
        },
    )
    await asyncio.sleep(0.9)

    initial_brief = {
        "target_persona": "Independent specialty clinic coordinators managing 40+ daily appointments",
        "core_pain_point": "18-24% last-minute patient no-shows leave high-cost doctor slots idle with <2 hours notice.",
        "hard_constraints": [
            f"Must ship a verifiable live demo within {duration_hours} hours",
            "Zero paid telephony/SMS gateways required for live judging",
            "Built strictly with team's declared Python + Web stack",
        ],
        "selected_angle": {
            "title": "ClinicRemind AI",
            "one_liner": "Automated LLM appointment reminder and rescheduling assistant for small clinics.",
            "core_mechanism": "Sends automated reminder messages and parses patient replies via LLM.",
            "search_queries": [
                "AI medical appointment reminder bot site:github.com",
                "clinic no-show reminder chatbot site:devpost.com",
                "automated patient reminder SaaS",
            ],
        },
        "alternative_angles": [
            {
                "title": "SlotBidding Waitlist Engine",
                "one_liner": "Real-time standby slot auctioning triggered by probabilistic no-show risk.",
                "core_mechanism": "Predicts cancellations 4h ahead and dispatches one-click claim tokens to standby patients.",
                "search_queries": [
                    "clinic standby slot auction site:github.com",
                    "predictive no-show waitlist backfill site:devpost.com",
                    "medical waitlist backfill engine",
                ],
            }
        ],
    }
    await emitter(
        "node_completed",
        {
            "node": "problem_deconstructor",
            "attempt": 1,
            "latency_ms": 920,
            "model": "gemini-2.5-flash (showcase)",
            "input_tokens": 640,
            "output_tokens": 410,
            "started_at": s1.isoformat(),
            "data": initial_brief,
        },
    )

    # Attempt 1: Market Scanner -> Triggers Pivot!
    s2 = datetime.now(timezone.utc)
    await emitter(
        "node_started",
        {
            "node": "market_scanner",
            "attempt": 1,
            "message": "Scanning GitHub, Devpost & web prior art for 'ClinicRemind AI'...",
        },
    )
    await asyncio.sleep(0.8)
    await emitter(
        "search_completed",
        {
            "node": "market_scanner",
            "provider": "showcase",
            "results_count": 4,
            "message": "Retrieved 4 live prior-art matches. Evaluating novelty...",
        },
    )
    await asyncio.sleep(0.6)

    saturated_report = {
        "existing_projects": [
            {
                "name": "med-reminder-llm",
                "url": "https://github.com/example/med-reminder-llm",
                "platform": "GitHub",
                "overlap_summary": "Open-source Twilio + GPT reminder bot with identical calendar webhook flow.",
            },
            {
                "name": "CarePing Bot",
                "url": "https://devpost.com/software/careping-bot",
                "platform": "Devpost",
                "overlap_summary": "2025 HealthHack submission offering automated SMS reminders for dental clinics.",
            },
        ],
        "novelty_score": 3,
        "saturation_verdict": "PIVOT",
        "differentiator_hook": "Needs non-generic backfill mechanics instead of basic reminders.",
        "pivot_reason": "Found saturated reminder chatbots across GitHub and Devpost. Pivoting to predictive slot backfill auctioning.",
    }
    await emitter(
        "node_completed",
        {
            "node": "market_scanner",
            "attempt": 1,
            "latency_ms": 1410,
            "model": "gemini-2.5-flash (showcase)",
            "input_tokens": 980,
            "output_tokens": 390,
            "started_at": s2.isoformat(),
            "data": saturated_report,
        },
    )
    await emitter(
        "pivot_triggered",
        {
            "novelty_score": 3,
            "pivot_number": 1,
            "rejected_title": "ClinicRemind AI",
            "reason": saturated_report["pivot_reason"],
        },
    )
    await asyncio.sleep(0.6)

    # Attempt 2: Problem Deconstructor (Pivoted)
    s3 = datetime.now(timezone.utc)
    await emitter(
        "node_started",
        {
            "node": "problem_deconstructor",
            "attempt": 2,
            "message": "Re-framing problem statement with a high-novelty differentiator...",
        },
    )
    await asyncio.sleep(0.9)

    pivoted_brief = {
        "target_persona": "Outpatient clinic operations managers losing $1,200+/day to unrecovered cancellations",
        "core_pain_point": "Standard reminder bots still leave 10% empty chairs because cancellations happen too late for manual phone trees.",
        "hard_constraints": initial_brief["hard_constraints"],
        "selected_angle": {
            "title": "SlotPulse — Predictive No-Show Backfill Engine",
            "one_liner": "Scores no-show risk 4 hours out and auto-auctions standby slots to nearby waitlisted patients.",
            "core_mechanism": "Computes per-slot no-show risk from weather/history/confirmation signals and runs an instant FIFO/priority claim cascade via simulated webhook cards.",
            "search_queries": [
                "predictive clinic standby slot auction site:github.com",
                "healthcare no-show backfill cascade site:devpost.com",
                "dynamic medical appointment liquidity engine",
            ],
        },
        "alternative_angles": [
            {
                "title": "Zero-Gap Diagnostics Router",
                "one_liner": "Cross-clinic imaging slot exchange for urgent radiology referrals.",
                "core_mechanism": "Matches urgent referrals with sudden MRI/CT cancellations within 5km.",
                "search_queries": ["radiology slot exchange site:github.com"],
            }
        ],
    }
    await emitter(
        "node_completed",
        {
            "node": "problem_deconstructor",
            "attempt": 2,
            "latency_ms": 900,
            "model": "gemini-2.5-flash (showcase)",
            "input_tokens": 820,
            "output_tokens": 440,
            "started_at": s3.isoformat(),
            "data": pivoted_brief,
        },
    )

    # Attempt 2: Market Scanner -> PASS
    s4 = datetime.now(timezone.utc)
    await emitter(
        "node_started",
        {
            "node": "market_scanner",
            "attempt": 2,
            "message": "Scanning GitHub, Devpost & web prior art for 'SlotPulse — Predictive No-Show Backfill Engine'...",
        },
    )
    await asyncio.sleep(0.9)
    await emitter(
        "search_completed",
        {
            "node": "market_scanner",
            "provider": "showcase",
            "results_count": 3,
            "message": "Retrieved 3 live sources. Verifying differentiator hook...",
        },
    )
    await asyncio.sleep(0.5)

    passed_report = {
        "existing_projects": [
            {
                "name": "waitlist-notifier",
                "url": "https://github.com/example/waitlist-notifier",
                "platform": "GitHub",
                "overlap_summary": "Static manual trigger that blasts all waitlisted users simultaneously causing race conditions.",
            },
            {
                "name": "DocQueue",
                "url": "https://devpost.com/software/docqueue",
                "platform": "Devpost",
                "overlap_summary": "In-clinic waiting room queue estimator without predictive pre-cancellation backfill.",
            },
        ],
        "novelty_score": 8,
        "saturation_verdict": "PASS",
        "differentiator_hook": "Atomic 15-minute exclusive claim-token cascade triggered proactively before cancellation via risk scoring.",
        "pivot_reason": None,
    }
    await emitter(
        "node_completed",
        {
            "node": "market_scanner",
            "attempt": 2,
            "latency_ms": 1350,
            "model": "gemini-2.5-flash (showcase)",
            "input_tokens": 940,
            "output_tokens": 370,
            "started_at": s4.isoformat(),
            "data": passed_report,
        },
    )

    # Agent 3: MVP Architect
    s5 = datetime.now(timezone.utc)
    await emitter(
        "node_started",
        {
            "node": "mvp_architect",
            "attempt": 1,
            "message": "Architecting time-boxed MVP, API routes, DB schema, and team task matrix...",
        },
    )
    await asyncio.sleep(1.1)

    mvp_spec = {
        "recommended_stack": {
            "frontend": "Streamlit / React Single-Board Live Simulator",
            "backend": "FastAPI + Async SQLite",
            "database": "SQLite (zero-config local persistence)",
            "ai_tools": "Google Gemini 2.5 Flash (Risk Explanation + Patient Reply Parser)",
        },
        "core_features": [
            "No-Show Risk Scorer: Computes 0-100 risk per appointment using lead time, past attendance, and confirmation lag.",
            "Atomic Claim-Token Cascade (Differentiator Hook): Locks a standby slot for 15 minutes per waitlisted patient to prevent double-booking races.",
            "Live Webhook & Chair-Utilization Simulator: Interactive demo console triggering mock cancellations and instant revenue-saved telemetry.",
        ],
        "cut_features": [
            "HIPAA / OAuth2 Multi-Clinic Authentication (Use pre-seeded clinic workspace)",
            "Paid Twilio SMS Billing Integration (Replace with in-app webhook simulator cards)",
            "Historical PDF Invoice Generator & Role-Based Admin Settings",
        ],
        "api_endpoints": [
            {
                "method": "GET",
                "path": "/api/v1/schedule",
                "purpose": "Fetch today's clinic slots with live no-show risk scores",
                "request_payload": "Query: ?clinic_date=2026-12-06",
                "response_payload": "{slots: [{id, doctor, time, risk_score, status}]}",
            },
            {
                "method": "POST",
                "path": "/api/v1/slots/{slot_id}/trigger-cascade",
                "purpose": "Mark slot at-risk/cancelled and dispatch exclusive claim token to top waitlist match",
                "request_payload": "{reason: 'patient_unconfirmed'}",
                "response_payload": "{claim_token, patient_name, expires_at, estimated_revenue_saved}",
            },
            {
                "method": "POST",
                "path": "/api/v1/claims/{token}/accept",
                "purpose": "Atomically reassign slot to standby patient and update utilization KPI",
                "request_payload": "{confirm: true}",
                "response_payload": "{status: 'BACKFILLED', new_utilization_pct: 96.4}",
            },
        ],
        "db_schema": [
            {
                "table_name": "appointments",
                "columns": [
                    "id (TEXT PK) - Unique slot UUID",
                    "doctor_name (TEXT) - Assigned physician",
                    "slot_time (TEXT) - ISO timestamp",
                    "risk_score (INTEGER) - 0-100 predicted no-show risk",
                    "status (TEXT) - CONFIRMED | AT_RISK | BACKFILLED",
                ],
            },
            {
                "table_name": "waitlist_claims",
                "columns": [
                    "token (TEXT PK) - Exclusive 15-min claim token",
                    "appointment_id (TEXT FK) - Target slot ID",
                    "patient_name (TEXT) - Standby candidate",
                    "claim_status (TEXT) - PENDING | ACCEPTED | EXPIRED",
                ],
            },
        ],
        "folder_structure": (
            "slotpulse/\n"
            "├── backend/\n"
            "│   ├── main.py          # FastAPI routes + cascade lock logic\n"
            "│   ├── risk_engine.py   # Deterministic + Gemini risk explainer\n"
            "│   ├── models.py        # SQLite tables & seed data\n"
            "│   └── slotpulse.db\n"
            "├── frontend/\n"
            "│   └── app.py           # Live War Room & Simulator UI\n"
            "└── README.md"
        ),
        "team_task_matrix": [
            {
                "member_name": first,
                "role_title": "Backend & Atomic Cascade Lead",
                "assigned_tasks": [
                    "Implement SQLite schema and realistic 12-slot clinic seed script",
                    "Build /trigger-cascade and /claims/{token}/accept with atomic lock",
                ],
                "estimated_hours": max(4, duration_hours // 3),
            },
            {
                "member_name": second,
                "role_title": "Frontend & Telemetry Simulator Lead",
                "assigned_tasks": [
                    "Build live schedule risk heatmap & revenue-recovered counter",
                    "Create interactive Standby Patient Phone Simulator panel for live demo",
                ],
                "estimated_hours": max(4, duration_hours // 3),
            },
            {
                "member_name": third,
                "role_title": "AI Scoring & Pitch Integration Lead",
                "assigned_tasks": [
                    "Wire Gemini 2.5 Flash risk rationale & natural-language waitlist ranking",
                    "Script 3-minute live demo flow and test end-to-end failure states",
                ],
                "estimated_hours": max(4, duration_hours // 3),
            },
        ],
        "hour_by_hour_roadmap": [
            "Hours 0-4: Lock schema, seed 12 realistic clinic slots, verify atomic claim endpoint.",
            "Hours 4-10: Connect Gemini risk rationale + build interactive schedule board.",
            "Hours 10-18: Build Standby Claim Simulator & live revenue-recovery KPI telemetry.",
            f"Hours 18-{duration_hours}: End-to-end demo rehearsal, edge-case hardening, and pitch recording.",
        ],
    }
    await emitter(
        "node_completed",
        {
            "node": "mvp_architect",
            "attempt": 1,
            "latency_ms": 1120,
            "model": "gemini-2.5-pro (showcase)",
            "input_tokens": 1150,
            "output_tokens": 920,
            "started_at": s5.isoformat(),
            "data": mvp_spec,
        },
    )

    # Agent 4: Pitch Coach
    s6 = datetime.now(timezone.utc)
    await emitter(
        "node_started",
        {
            "node": "pitch_coach",
            "attempt": 1,
            "message": "Crafting 3-minute live demo choreography and adversarial judge Q&A...",
        },
    )
    await asyncio.sleep(0.8)

    pitch_blueprint = {
        "tagline": "Turn predicted clinic no-shows into recovered patient care in 90 seconds.",
        "elevator_pitch_30s": (
            "Small clinics lose 20% of daily capacity to last-minute no-shows because reminder bots only notify—they don't backfill. "
            "SlotPulse scores cancellation risk 4 hours ahead and runs an atomic, 15-minute exclusive claim cascade to fill empty chairs automatically."
        ),
        "demo_script_3min": [
            {
                "timestamp": "0:00 - 0:30",
                "section_title": "The Hook & $1,200/Day Leak",
                "spoken_script": "Every unrecovered 30-minute specialist slot costs a neighborhood clinic $180 and delays care for a patient on the waitlist.",
                "on_screen_action": "Show the Clinic Schedule Board highlighting two red 85%-risk afternoon slots.",
            },
            {
                "timestamp": "0:30 - 1:15",
                "section_title": "Predictive Risk Detection",
                "spoken_script": "Instead of waiting for a 2 PM no-show, SlotPulse flags unconfirmed high-risk slots 4 hours early with transparent AI reasoning.",
                "on_screen_action": "Hover/select Dr. Nair's 2:30 PM slot to reveal the Gemini risk rationale card.",
            },
            {
                "timestamp": "1:15 - 2:15",
                "section_title": "Live Atomic Claim Cascade",
                "spoken_script": "Watch what happens when we trigger the cascade: only the #1 prioritized standby patient receives an exclusive 15-minute claim token—zero double-booking race conditions.",
                "on_screen_action": "Click 'Trigger Backfill Cascade', switch to the Simulated Patient Card, and click 'Claim 2:30 PM Slot'.",
            },
            {
                "timestamp": "2:15 - 2:45",
                "section_title": "Architecture & Scope Discipline",
                "spoken_script": "Under the hood, FastAPI handles atomic SQLite row locking while Gemini ranks waitlist urgency and travel proximity.",
                "on_screen_action": "Show live utilization jumping from 78% to 94% and +$180 revenue recovered.",
            },
            {
                "timestamp": "2:45 - 3:00",
                "section_title": "Closing Impact",
                "spoken_script": "Zero new hardware, zero SMS blast spam, and immediate ROI for independent clinics. We're SlotPulse—thank you.",
                "on_screen_action": "Hold on final KPI summary screen.",
            },
        ],
        "judging_rubric_alignment": {
            "Innovation": "Replaces generic reminder bots with proactive risk-triggered atomic slot auctioning.",
            "Execution": "Working end-to-end FastAPI locking, SQLite persistence, and live interactive claim simulator.",
            "Impact": "Directly recovers lost clinical capacity and reduces patient wait times for urgent care.",
            "Presentation": "Live two-sided clinic + patient simulator proves the core differentiator in under 60 seconds.",
        },
        "judge_qa_prep": [
            {
                "tough_question": "Why wouldn't an existing EHR like Epic or Practo already handle this?",
                "judge_intent": "Tests whether you understand market reality and small-clinic adoption barriers.",
                "winning_answer": "Enterprise EHRs target large hospitals and charge $500+/mo add-ons, while small clinics rely on basic spreadsheets and send mass blasts that create double-bookings.",
            },
            {
                "tough_question": "What happens if the original patient actually shows up after you gave away their slot?",
                "judge_intent": "Tests edge-case operational safety.",
                "winning_answer": "The cascade only triggers if a patient misses the T-4h confirmation window and explicitly clicks 'Release' or fails two escalation checks, preserving a guaranteed grace buffer.",
            },
            {
                "tough_question": "How do you prevent two standby patients from claiming the same slot simultaneously?",
                "judge_intent": "Tests technical depth on concurrency.",
                "winning_answer": "We issue single-recipient time-boxed claim tokens backed by an atomic database state transition (`PENDING -> ACCEPTED`) inside a transaction lock.",
            },
            {
                "tough_question": "Isn't using an LLM for risk scoring overkill compared to logistic regression?",
                "judge_intent": "Tests architectural pragmatism.",
                "winning_answer": "Numeric scoring uses lightweight deterministic heuristics, while Gemini parses messy natural-language patient replies ('stuck in traffic, can come at 4') and explains priority to staff.",
            },
            {
                "tough_question": "How would you deploy this without HIPAA violations in the real world?",
                "judge_intent": "Tests production security awareness.",
                "winning_answer": "Our cascade engine only transmits anonymized slot tokens and first-name initials to the LLM layer, keeping full PHI isolated inside the clinic's local database.",
            },
        ],
    }
    await emitter(
        "node_completed",
        {
            "node": "pitch_coach",
            "attempt": 1,
            "latency_ms": 820,
            "model": "gemini-2.5-flash (showcase)",
            "input_tokens": 1020,
            "output_tokens": 780,
            "started_at": s6.isoformat(),
            "data": pitch_blueprint,
        },
    )

    return {
        "problem_brief": pivoted_brief,
        "market_report": passed_report,
        "mvp_spec": mvp_spec,
        "pitch_blueprint": pitch_blueprint,
        "pivot_count": 1,
        "total_tokens_used": 7370,
    }
