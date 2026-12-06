# HackForge — Multi-Agent Hackathon Idea Validation & MVP Studio

**HackForge** is an end-to-end multi-agent AI engineering studio built with **LangGraph**, **FastAPI**, **Google Gemini**, **Tavily / DuckDuckGo Search**, **SQLite**, and **Streamlit**.

Given a raw hackathon problem statement (or open theme), sprint duration (`12h`–`72h`), and your team's real technical skills, four specialized AI agents collaborate through a cyclic validation pipeline to deconstruct the problem, scan GitHub/Devpost for prior-art clones, automatically pivot away from saturated ideas, architect a ruthless time-boxed MVP, and generate a timed 3-4 minutes demo script with judge Q&A preparation.



## Why HackForge Exists

Single-prompt chatbots fail hackathon teams in four predictable ways:

| Hackathon Failure Mode | How HackForge Solves It |
| :--- | :--- |
| **Analysis Paralysis** | Translates broad themes (*"AI in Healthcare"*) into a concrete end-user persona, acute pain point, and buildable mechanism in seconds. |
| **The Wrapper / Clone Trap** | Runs live prior-art searches across **GitHub**, **Devpost**, and web directories, scores novelty (`1–10`), and **automatically triggers a pivot** when `novelty_score < 5`. |
| **Scope Creep & Broken Demos** | Enforces a **Rule of 3** (`core_features` capped at 3), explicitly lists banned scope-creep features (`cut_features` like OAuth, billing, admin dashboards), and generates REST endpoints, DB schema, folder layout, and per-member tasks matched to your team's stack. |
| **Weak Pitch & Judge Q&A** | Produces a 30s elevator hook, a timestamped 3-minute live demo choreography (spoken script + exact on-screen clicks), rubric alignment, and 5 adversarial judge Q&A pairs. |

---

## System Architecture

```text
+-----------------------------------------------------------------------------+
|                    STREAMLIT WORKBENCH (frontend/streamlit_app.py)          |
|  [Track Presets & Team Roster]  [Live SSE Pipeline]  [4-Tab Blueprint UI]   |
|  * Supports standalone single-app mode via embedded uvicorn daemon thread   |
+--------------------------------------+--------------------------------------+
                                       | REST + Server-Sent Events (SSE)
                                       v
+-----------------------------------------------------------------------------+
|                       FASTAPI GATEWAY (backend/app/main.py)                 |
|  POST /api/v1/sessions/validate     GET /api/v1/sessions/{id}/stream        |
|  POST /api/v1/sessions/{id}/rerun-node   GET /api/v1/sessions/{id}/export/md|
+--------------------------------------+--------------------------------------+
                                       | Invokes Stateful Graph
                                       v
+-----------------------------------------------------------------------------+
|               LANGGRAPH CYCLIC STATE MACHINE (backend/app/graph.py)         |
|                                                                             |
|   [START]                                                                   |
|      │                                                                      |
|      ▼                                                                      |
|  [1. problem_deconstructor] ◄────────────────────────┐                      |
|      │                                               │ (novelty_score < 5   |
|      ▼                                               │  AND pivot_count < 2)|
|  [2. market_scanner] ──► should_pivot_router ────────┘                      |
|      │                                                                      |
|      │ (novelty_score >= 5 OR pivot_count == 2)                             |
|      ▼                                                                      |
|  [3. mvp_architect] ──► [4. pitch_coach] ──► [END]                          |
+--------------------------------------+--------------------------------------+
                                       | Checkpoints & Telemetry
                                       v
+-----------------------------------------------------------------------------+
|              PERSISTENCE LAYER (SQLAlchemy Async + SQLite / aiosqlite)      |
|  validation_sessions  |  agent_execution_logs  |  LangGraph checkpoints     |
+-----------------------------------------------------------------------------+
```

### Why LangGraph (Instead of Plain LangChain Chains or CrewAI)

- **Bounded Cyclic Routing:** Plain LangChain LCEL chains are Directed Acyclic Graphs (`A -> B -> C`). HackForge requires a **cycle** where the Market Scanner can reject a saturated idea (`novelty_score < 5`) and send accumulated `rejected_angles` back to the Problem Deconstructor (capped at 2 pivots). LangGraph models this natively with `StateGraph` and conditional edges.
- **Deterministic Engineering Control vs. Free-Form Agent Chatter:** CrewAI optimizes for open-ended persona conversations, which increases token overhead and introduces unpredictable routing. HackForge uses LangGraph for strict Pydantic v2 structured handoffs (`with_structured_output`), deterministic state transitions, real-time per-node SSE telemetry, and surgical single-node regeneration (`/rerun-node`) without re-running upstream search.
- **Best of Both:** `langchain-google-genai` and `langchain-core` power structured Gemini outputs and automatic retries *inside* each node, while LangGraph orchestrates the stateful graph across nodes.

---

## Multi-Agent Specifications

| Agent Node | Model & Temp | Structured Contract | Key Responsibilities & Guardrails |
| :--- | :--- | :--- | :--- |
| **1. Problem Deconstructor**<br>`node_problem_deconstructor` | `gemini-2.5-flash`<br>`temp=0.4` | `ProblemBrief` | Wraps user text in XML delimiters (`<user_problem_statement>`) against prompt injection; defines persona, pain point, constraints, strongest `selected_angle`, 2 backups, and 3 targeted search queries. Avoids any `rejected_angles` on pivot retries. |
| **2. Market & Clone Scanner**<br>`node_market_scanner` | `gemini-2.5-flash`<br>`temp=0.1` + Search | `MarketScanReport` | Queries **Tavily** in parallel across `site:github.com`, `site:devpost.com`, and product directories (with automatic **DuckDuckGo** failover). Truncates snippets to 400 chars (`[SOURCE_N]`), scores novelty (`1–10`), crafts a `differentiator_hook`, and runs `sanitize_market_report_urls()` to strip any URL not returned by live search. |
| **3. MVP Architect**<br>`node_mvp_architect` | `gemini-2.5-pro`<br>`temp=0.2` (Flash fallback) | `MVPSpec` | Enforces the **Rule of 3** (`core_features` `max_length=3` including the differentiator hook), populates banned `cut_features`, designs REST `api_endpoints`, normalized `db_schema`, ASCII `folder_structure`, per-member `team_task_matrix`, and `hour_by_hour_roadmap`. |
| **4. Pitch & Demo Coach**<br>`node_pitch_coach` | `gemini-2.5-flash`<br>`temp=0.5` | `PitchBlueprint` | Generates `tagline`, `elevator_pitch_30s`, timestamped `demo_script_3min` (pairing `spoken_script` with `on_screen_action`), 4-pillar `judging_rubric_alignment`, and exactly 5 adversarial `judge_qa_prep` entries. |

---

## Tech Stack

- **Backend:** Python 3.12, FastAPI, Pydantic v2, Uvicorn, `slowapi` rate limiting
- **AI & Orchestration:** LangGraph (`StateGraph`, `AsyncSqliteSaver` with `MemorySaver` fallback), `langchain-google-genai`, Google Gemini 2.5 Flash & Pro
- **Search Grounding:** `tavily-python` + `duckduckgo-search` (`DDGS`) automatic fallback
- **Persistence:** SQLAlchemy 2.0 Async ORM + `aiosqlite` (SQLite locally; configurable to PostgreSQL via `DATABASE_URL`)
- **Frontend:** Streamlit (`1.40+`) with custom porcelain/cobalt design system (`Plus Jakarta Sans` & `JetBrains Mono`), animated SVG radial novelty gauge, live SSE pipeline stepper, 4-tab Blueprint Studio, targeted stage regeneration, and Markdown `.md` export
- **Testing & Containers:** `pytest`, `pytest-asyncio`, `httpx`, Streamlit `AppTest`, Docker & Docker Compose

---

## Repository Structure

```text
hackforge/
├── backend/
│   ├── app/
│   │   ├── config.py          # Pydantic settings (.env loader)
│   │   ├── database.py        # Async SQLAlchemy engine & session setup
│   │   ├── models.py          # validation_sessions & agent_execution_logs ORM tables
│   │   ├── schemas.py         # Pydantic contracts for all 4 agents & REST API
│   │   ├── prompts.py         # System prompts & prompt-injection XML boundaries
│   │   ├── tools.py           # Tavily + DuckDuckGo search & URL anti-hallucination filter
│   │   ├── nodes.py           # LangGraph async agent nodes + token/latency emitters
│   │   ├── graph.py           # StateGraph topology & should_pivot_router
│   │   ├── demo_data.py       # Deterministic showcase simulation runner (no API key needed)
│   │   ├── exporter.py        # Markdown War Room dossier compiler
│   │   └── main.py            # FastAPI endpoints, SSE EventStreamHub & background executor
│   ├── tests/
│   │   ├── test_schemas.py    # Schema bounds & Rule-of-3 tests
│   │   ├── test_router.py     # Pivot routing & URL sanitizer tests
│   │   └── test_pipeline.py   # End-to-end API, SSE, export & cyclic graph tests
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── streamlit_app.py       # Streamlit UI, SSE client, secrets sync & embedded backend launcher
│   ├── components.py          # Modular HTML/SVG components & 4-tab Blueprint views
│   ├── presets.py             # 5 built-in hackathon track presets
│   └── styles.py              # Design tokens, typography, animations & micro-interactions
├── .streamlit/config.toml       # Streamlit light theme configuration
├── requirements.txt           # Root dependency file for Streamlit Community Cloud
├── docker-compose.yml         # Multi-container backend + frontend setup
├── start_hackforge.ps1        # Windows one-command local launcher
├── pytest.ini
└── .env.example
```

---

## API Reference

Base URL: `http://127.0.0.1:8000`

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Service liveness and provider key readiness (`has_google_key`, `has_tavily_key`) |
| `POST` | `/api/v1/sessions/validate` | Rate-limited (`10/minute`) kickoff returning `202 Accepted` with `session_id` and `stream_url` |
| `GET` | `/api/v1/sessions/{session_id}/stream` | Server-Sent Events (SSE) stream with history replay (`node_started`, `search_completed`, `node_completed`, `pivot_triggered`, `pipeline_completed`) |
| `GET` | `/api/v1/sessions` | List recent persisted validation runs |
| `GET` | `/api/v1/sessions/{session_id}` | Fetch complete session JSON including all 4 blueprints and execution logs |
| `POST` | `/api/v1/sessions/{session_id}/rerun-node` | Regenerate `mvp_architect` (and sync `pitch_coach`) or `pitch_coach` with an `override_instruction` |
| `GET` | `/api/v1/sessions/{session_id}/export/markdown` | Download full War Room Blueprint as `.md` |
| `DELETE` | `/api/v1/sessions/{session_id}` | Delete a persisted session |

---

## Quick Start (Local)

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
# Add GOOGLE_API_KEY (and optional TAVILY_API_KEY) to .env
```
> **No API key yet?** You can enter keys directly inside the **Engine & API Keys** sidebar drawer, or switch to **Showcase Simulation Mode** to test the live SSE pipeline, auto-pivot banner, 4-tab Blueprint Studio, and Markdown export deterministically.

### 2. Install Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. Run HackForge
- **One-command Windows launcher (starts FastAPI + Streamlit):**
  ```powershell
  .\start_hackforge.ps1
  ```
- **Or single-process Streamlit mode** (automatically starts FastAPI in a background thread):
  ```powershell
  .\.venv\Scripts\streamlit.exe run frontend\streamlit_app.py --server.port 8501
  ```
- **Or two separate terminals:**
  ```powershell
  # Terminal 1 — FastAPI Backend
  cd backend
  ..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000

  # Terminal 2 — Streamlit Frontend
  .\.venv\Scripts\streamlit.exe run frontend\streamlit_app.py --server.port 8501
  ```

Open **http://localhost:8501** in your browser.

---

## Deploy on Streamlit Community Cloud (Single-App Mode)

`frontend/streamlit_app.py` automatically syncs `st.secrets` into environment variables and runs the FastAPI + LangGraph engine in a background daemon thread when no external `HACKFORGE_API_URL` is configured:

1. Push this repository to GitHub (root `requirements.txt` points to `backend/requirements.txt`).
2. Go to [share.streamlit.io](https://share.streamlit.io) and create an app:
   - **Main file path:** `frontend/streamlit_app.py`
   - **Python version:** `3.12`
3. Under **App Settings → Secrets**, add:
   ```toml
   GOOGLE_API_KEY = "your-gemini-api-key"
   TAVILY_API_KEY = "your-tavily-api-key"  # optional; DuckDuckGo fallback active
   ```
4. Click **Deploy**. *(Note: local SQLite files on Streamlit Cloud free tier reset if the app container restarts after inactivity.)*

---

## Deploy with Docker Compose

```bash
cp .env.example .env
# Set GOOGLE_API_KEY in .env
docker compose up --build -d
```

---

## Running Tests

```powershell
.\.venv\Scripts\pytest.exe backend\tests -v
```
