## AI-First CRM – HCP Log Interaction Screen

This repo contains a complete, production-ready implementation of the assignment:
an AI-first CRM screen where **only the AI assistant (LangGraph + Groq)** can
populate the HCP interaction form.

### Architecture

- **Frontend**
  - React + Vite
  - Redux Toolkit for global interaction state
  - Google **Inter** font
  - Split layout:
    - Left: **read-only Interaction Details Form**
    - Right: **AI Assistant chat**
  - The form is **fully disabled** – it is updated only from API responses.

- **Backend**
  - FastAPI
  - LangGraph agent orchestrating tools
  - Groq LLM (`gemma2-9b-it` by default)
  - SQLAlchemy models
  - MySQL-compatible schema (with SQLite fallback for quick local runs)

- **LangGraph Agent**
  - State model: `InteractionState` (`backend/schemas.py`)
  - Graph: `backend/langgraph_agent.py`
  - Tools (all LLM-powered, update shared state):
    1. `LogInteractionTool` – extract structured fields from free text
    2. `EditInteractionTool` – detect and apply partial updates
    3. `SummarizeInteractionTool` – generate narrative summary
    4. `FollowUpSuggestionTool` – propose follow-up actions
    5. `SentimentAnalysisTool` – (re)compute sentiment only

### LangGraph flow

1. Frontend sends user message to `POST /chat` (or `/log-interaction`, `/edit-interaction`, `/tools/*`).
2. Backend wraps this in an `InteractionState` with `last_user_message`.
3. `langgraph_agent.detect_intent` calls Groq to classify intent:
   - `"log" | "edit" | "summarize" | "followup" | "sentiment"`.
4. LangGraph routes to the corresponding tool node:
   - Each tool calls Groq with a **JSON-focused prompt** and updates `InteractionState`.
5. Updated `InteractionState` is:
   - Persisted via SQLAlchemy to `interactions` table.
   - Returned as JSON to the frontend.
6. Redux stores this JSON under `state.interaction.interaction`, which drives the read-only form.

**Rule enforcement:** Users cannot edit the form directly. The only way to
change any field is to send natural-language instructions to the AI assistant,
which then uses LangGraph tools and LLM reasoning to update the shared state.

### Backend endpoints

- `GET /health` – simple health check.
- `POST /chat` – main smart endpoint:
  - Runs full LangGraph pipeline (intent detection + tools).
  - Creates or updates the current interaction row in the DB.
  - Returns the full `InteractionState` plus `id`.
- `POST /log-interaction` – force run `LogInteractionTool`.
- `POST /edit-interaction` – force run `EditInteractionTool`.
- `POST /tools/summarize` – force run `SummarizeInteractionTool`.
- `POST /tools/followup` – force run `FollowUpSuggestionTool`.
- `POST /tools/sentiment` – force run `SentimentAnalysisTool`.
- `/interactions` CRUD endpoints:
  - `GET /interactions`
  - `GET /interactions/{id}`
  - `POST /interactions`
  - `PUT /interactions/{id}`

> Note: the frontend currently uses `/chat` only, which is sufficient to
demonstrate all core behaviors required by the assignment.

### Database schema (MySQL)

SQL script: `sql/schema.sql`

```sql
CREATE DATABASE ai_crm;
USE ai_crm;

CREATE TABLE interactions (
  id INT AUTO_INCREMENT PRIMARY KEY,
  hcp_name VARCHAR(255),
  date VARCHAR(50),
  topics VARCHAR(255),
  sentiment VARCHAR(50),
  materials VARCHAR(255),
  summary VARCHAR(500),
  followup VARCHAR(500)
);
```

SQLAlchemy model: `backend/models.py`

### Configuration

Environment variables (backend):

- `GROQ_API_KEY` – your Groq API key.
- `DATABASE_URL` – SQLAlchemy URL.
  - Example for MySQL:
    - `mysql+pymysql://user:password@localhost/ai_crm`
  - If omitted, backend falls back to:
    - `sqlite:///./ai_crm.db` (useful for quick local testing).
#### Using `backend/.env` (recommended)

Because `.env` files typically should not be committed, this repo includes a helper script:

```powershell
cd backend
.\create_env.ps1
```

This will create `backend/.env` and the backend will automatically load it on startup.

### How to run locally

#### 1. Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# Option A: create backend/.env (recommended)
.\create_env.ps1

# Option B: Set env vars (example, PowerShell)
# $env:GROQ_API_KEY = "YOUR_GROQ_KEY"
# $env:DATABASE_URL = "mysql+pymysql://root:password@localhost/ai_crm"

python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

#### 2. Frontend

```bash
cd frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

Vite is configured to proxy API calls to the backend:

- `/chat`, `/health`, `/interactions`, `/log-interaction`, `/edit-interaction`, `/tools/*`

Open the app at: `http://localhost:5173/`

### Frontend behavior

- **Left panel – Interaction Details Form**
  - Labels inspired by the reference screenshot.
  - All inputs and textareas are `disabled`.
  - Values come from `state.interaction.interaction` in Redux.

- **Right panel – AI Assistant Chat**
  - Simple chat history (user & AI messages).
  - Textarea + **Log** button posts to `/chat` through Redux thunk `sendChat`.
  - On success, the returned interaction state updates Redux and the read-only form.

Example conversation:

1. User:\
   `Today I met Dr. Smith, discussed Product X, sentiment was positive, shared brochures`
   - `LogInteractionTool` extracts and fills:
     - `hcp_name = "Dr. Smith"`
     - `date = <resolved "today">`
     - `topics = "Product X"`
     - `sentiment = "Positive"`
     - `materials = "brochures"`

2. User:\
   `Actually name was Dr. John and sentiment was negative`
   - `EditInteractionTool` returns only:
     - `{"hcp_name": "Dr. John", "sentiment": "Negative"}`
   - Only those two fields update; others remain unchanged.

### Production-readiness notes

- FastAPI + Uvicorn + SQLAlchemy pattern ready for containerization.
- LangGraph agent is isolated in `backend/langgraph_agent.py` for easy extension.
- All LLM calls:
  - Use the Groq SDK.
  - Ask explicitly for JSON when needed; parsed with `json.loads`.
  - Avoid `eval` and ad-hoc string parsing.
- CORS is enabled for the Vite dev origin.
- Frontend and backend are decoupled via a clean JSON API (`/chat` and friends).

