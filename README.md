# WorldSim — AI-Powered Open-Ended Simulation Sandbox

WorldSim is a domain-independent, stateful simulation sandbox. Describe any scenario in natural language—billionaires swapping companies, cross-universe anime clashes, medieval wars, or Mars survival—and WorldSim compiles a structured world, simulates autonomous agents turn by turn, visualizes who's winning live, lets you inject mid-simulation plot twists, and delivers a final Aftermath verdict.

## Architecture Overview

- **Backend (`backend/`):** Python 3.12, FastAPI, Pydantic v2, SQLAlchemy + SQLite (WAL mode), WebSockets.
  - **Authoritative 8-Step Engine:** Read State → Scoped Agent Decisions → Deterministic Rules & Precondition Validation (zero `eval()`) → Resolution (extensible `CombatResolver` & `ResourceSurvivalResolver` + AI Adjudication fallback) → `StateManager` Mutations → Bounded Agent Memory → Read-Only World Narration → Persist Events & World Snapshots.
  - **Provider-Independent LLM Layer:** Supports `gemini` (official `google-genai` SDK Interactions API, default `gemini-4-hydrogen`) and `mock` (offline deterministic provider for development and automated testing).
- **Frontend (`frontend/`):** React 19, Vite, TypeScript, Tailwind CSS v4, Framer Motion, Zustand, React Router, Lucide Icons.
  - **Dashboard:** Open-ended scenario input, quick sample ideas, persisted simulations.
  - **World Preview & Editor:** Inspect and edit entities, goals, attributes, rules, and AI assumptions before starting.
  - **Live Simulation:** Live Winning-Side Bar Chart, compact pictorial Turn Cards, Cast & Status Inspector, historical Timeline snapshots, Auto-Play / Pause / Next Turn / Speed controls over WebSockets, and live **Inject Twist** User Interventions.
  - **Aftermath Verdict:** Winner trophy summary, final scoreboard, key turning points, and one-click **Markdown** and **JSON** export.

---

## Local Setup

### 1. Install Dependencies

**Backend (Python 3.12+):**
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

**Frontend (Node 20+):**
```powershell
cd frontend
npm install
```

### 2. Configure Environment Variables

Copy `.env.example` to `backend/.env` and edit as needed:
```env
# Use "mock" for zero-cost offline testing, or "gemini" for live Google Gemini AI
LLM_PROVIDER=mock
GEMINI_API_KEY=
GEMINI_MODEL=gemini-4-hydrogen
DATABASE_URL=sqlite:///./worldsim.db
FRONTEND_ORIGIN=http://localhost:5173
```

### 3. Switch to Live Google Gemini AI

1. Get an API key from Google AI Studio.
2. Open `backend/.env` and set:
   ```env
   LLM_PROVIDER=gemini
   GEMINI_API_KEY=your_actual_key_here
   GEMINI_MODEL=gemini-4-hydrogen
   ```
3. Restart the backend server. The header badge will switch from **Mock Mode** to **Gemini AI Live**.

### 4. Start the Backend

```powershell
cd backend
.\.venv\Scripts\uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs: http://127.0.0.1:8000/docs

### 5. Start the Frontend

```powershell
cd frontend
npm run dev
```
App URL: http://127.0.0.1:5173/

### 6. Run Tests

**Backend (`pytest`, uses Mock LLM provider — zero API credits):**
```powershell
cd backend
.\.venv\Scripts\pytest -v
```

**Frontend (TypeScript build + Vitest):**
```powershell
cd frontend
npm run build
npm test
```
