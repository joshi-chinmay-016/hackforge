# HackForge — Multi-Agent Hackathon Idea Validation & MVP Studio

**HackForge** is an end-to-end multi-agent AI engineering studio powered by **LangGraph**, **FastAPI**, **Google Gemini**, **Tavily / DuckDuckGo Search**, **SQLite**, and a custom-designed **Streamlit** workspace.

It replaces unstructured single-prompt LLM brainstorming with a deterministic, cyclic 4-agent validation pipeline:
1. **Problem Deconstructor** (`gemini-2.5-flash`) — Strips buzzwords into a concrete persona, pain point, constraints, and searchable solution angles.
2. **Market & Clone Scanner** (`gemini-2.5-flash` + Tavily / DuckDuckGo) — Searches GitHub, Devpost, and ProductHunt for prior art, verifies URLs against search results, and triggers up to 2 automatic pivots if `novelty_score < 5`.
3. **MVP Architect** (`gemini-2.5-pro` with Flash fallback) — Enforces the Rule of 3 (max 3 core features), explicitly bans scope-creep features, and outputs REST endpoints, DB tables, repo layout, and team task splits.
4. **Pitch & Demo Coach** (`gemini-2.5-flash`) — Generates a 30s elevator pitch, timed 3-minute live demo choreography, judging rubric alignment, and 5 adversarial judge Q&A pairs.

---

## Quick Start (Local)

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
# Add GOOGLE_API_KEY (and optional TAVILY_API_KEY) to .env
```
> **Note:** You can also enter keys directly in the **Engine & API Keys** sidebar drawer or run the built-in **Showcase Simulation Mode** to explore the full live SSE pipeline and 4-tab Blueprint Studio without API keys.

### 2. Install Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
```

### 3. Launch Backend + Streamlit Studio
```powershell
.\start_hackforge.ps1
```
Or start them in two separate terminals:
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

HackForge automatically starts its embedded FastAPI + LangGraph engine in a background thread when launched directly via Streamlit, and reads keys from `st.secrets`:

1. Push the repository to GitHub (root `requirements.txt` points to `backend/requirements.txt`).
2. Create a new app on [share.streamlit.io](https://share.streamlit.io):
   - **Main file path:** `frontend/streamlit_app.py`
   - **Python version:** `3.12`
3. In **App Settings → Secrets**, add:
   ```toml
   GOOGLE_API_KEY = "your-gemini-api-key"
   TAVILY_API_KEY = "your-tavily-api-key"  # optional; DuckDuckGo fallback active
   ```
4. Click **Deploy**. *(Note: SQLite persistence on Streamlit Cloud free tier resets if the app container restarts after inactivity.)*

---

## Running Tests
```powershell
.\.venv\Scripts\pytest.exe backend\tests -v
```
