"""Built-in hackathon track presets (FR-01) and default team templates."""

TRACK_PRESETS = {
    "HealthTech": {
        "label": "HealthTech · Clinic No-Show Backfill",
        "problem": (
            "Build an AI tool that helps small independent clinics reduce missed patient "
            "appointments, predict last-minute cancellations, and backfill empty doctor "
            "slots efficiently."
        ),
        "duration": 24,
        "constraints": "Must run on free-tier APIs; simulate SMS/WhatsApp webhooks in-app without paid Twilio.",
        "team": [
            {"name": "Rohan", "skills": "Python, FastAPI, SQLite"},
            {"name": "Sneha", "skills": "Streamlit, React, UI Design"},
            {"name": "Karthik", "skills": "Gemini API, LangGraph, Data Modeling"},
        ],
    },
    "FinTech": {
        "label": "FinTech · Freelancer Tax & Cashflow",
        "problem": (
            "Create an intelligent cashflow and invoice-timing assistant for gig workers and "
            "freelance developers that prevents surprise quarterly tax shortfalls and flags "
            "late-paying client invoices early."
        ),
        "duration": 36,
        "constraints": "No live Plaid banking OAuth needed; use realistic CSV/JSON transaction ingestion.",
        "team": [
            {"name": "Aarav", "skills": "Python, FastAPI, Pandas"},
            {"name": "Meera", "skills": "TypeScript, Next.js, Tailwind CSS"},
        ],
    },
    "Developer Tools": {
        "label": "DevTools · PR Regression & Test Gap Guard",
        "problem": (
            "Build a lightweight developer tool that inspects pull request diffs in real time, "
            "identifies untested edge-case branches, and auto-generates minimal reproducible "
            "pytest suites before code review."
        ),
        "duration": 24,
        "constraints": "Must work on local git diffs via CLI or FastAPI upload without enterprise GitHub App permissions.",
        "team": [
            {"name": "Vikram", "skills": "Python, AST parsing, pytest, FastAPI"},
            {"name": "Ananya", "skills": "Gemini API, Streamlit, Developer UX"},
        ],
    },
    "Sustainability": {
        "label": "Sustainability · Cold-Chain Spoilage Tracker",
        "problem": (
            "Design a farm-to-mandi cold-chain spoilage risk platform that predicts perishable "
            "produce degradation from transit delays and reroutes at-risk batches to nearby "
            "community buyers before spoilage."
        ),
        "duration": 48,
        "constraints": "Simulate IoT temperature telemetry streams; zero physical sensors required for demo.",
        "team": [
            {"name": "Diya", "skills": "Python, FastAPI, Time-series heuristics"},
            {"name": "Kabir", "skills": "React, Mapbox/Leaflet, UI Design"},
            {"name": "Neha", "skills": "Gemini API, SQLite, Pitching"},
        ],
    },
    "EdTech": {
        "label": "EdTech · Lab Viva & Concept Debugger",
        "problem": (
            "Build an interactive engineering lab companion that listens to how a student "
            "explains their buggy code or circuit logic, pinpoints the exact mental-model "
            "misconception, and runs a Socratic 3-question check."
        ),
        "duration": 24,
        "constraints": "Text + code snippet input primary; optional browser speech-to-text.",
        "team": [
            {"name": "Ishaan", "skills": "Python, LangChain, Gemini API"},
            {"name": "Tara", "skills": "Streamlit, Frontend UX, Prompt Engineering"},
        ],
    },
}
