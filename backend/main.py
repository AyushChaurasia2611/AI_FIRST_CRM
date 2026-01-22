import re
from datetime import datetime
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc

from db import Base, SessionLocal, engine
from models import Interaction
from schemas import InteractionCreate, InteractionRead, InteractionState, InteractionUpdate
from langgraph_agent import agent

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()

app = FastAPI()

# Allow the Vite dev server to call the API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Create tables on startup (SQLite / local dev convenience)
Base.metadata.create_all(bind=engine)


def _extract_hcp_name(text: str) -> str | None:
    # Very small heuristic: look for "Dr <Name>" or "Dr. <Name>"
    m = re.search(r"\bdr\.?\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b", text)
    return f"Dr {m.group(1)}" if m else None


def _extract_date(text: str) -> str | None:
    # Accept YYYY-MM-DD or DD/MM/YYYY
    m = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", text)
    if m:
        return m.group(1)
    m = re.search(r"\b(\d{1,2})/(\d{1,2})/(\d{4})\b", text)
    if m:
        d, mo, y = m.group(1), m.group(2), m.group(3)
        return f"{y}-{int(mo):02d}-{int(d):02d}"
    return None


def _sentiment(text: str) -> str | None:
    t = text.lower()
    pos = any(w in t for w in ["good", "great", "positive", "happy", "satisfied", "improved"])
    neg = any(w in t for w in ["bad", "poor", "negative", "angry", "upset", "worse", "complaint"])
    if pos and not neg:
        return "positive"
    if neg and not pos:
        return "negative"
    if pos and neg:
        return "mixed"
    return "neutral"


def _topics(text: str) -> str | None:
    # Pick a few “topic-ish” keywords if present
    keywords = [
        "dosage",
        "side effects",
        "pricing",
        "availability",
        "efficacy",
        "safety",
        "sample",
        "clinical trial",
        "guidelines",
    ]
    found: list[str] = []
    tl = text.lower()
    for k in keywords:
        if k in tl:
            found.append(k)
    return ", ".join(found) if found else None


@app.get("/health")
def health():
    return {"ok": True, "time": datetime.utcnow().isoformat()}


@app.get("/interactions", response_model=list[InteractionRead])
def list_interactions(limit: int = 50):
    db = SessionLocal()
    try:
        rows = (
            db.query(Interaction)
            .order_by(desc(Interaction.id))
            .limit(max(1, min(limit, 200)))
            .all()
        )
        return rows
    finally:
        db.close()


@app.get("/interactions/{interaction_id}", response_model=InteractionRead)
def get_interaction(interaction_id: int):
    db = SessionLocal()
    try:
        row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="Interaction not found")
        return row
    finally:
        db.close()


@app.post("/interactions", response_model=InteractionRead)
def create_interaction(payload: InteractionCreate):
    # Validate that at least one field is provided
    data = payload.model_dump()
    if all(v is None or v == "" for v in data.values()):
        raise HTTPException(status_code=400, detail="At least one field must be provided")
    db = SessionLocal()
    try:
        row = Interaction(**payload.model_dump())
        db.add(row)
        db.commit()
        db.refresh(row)
        return row
    finally:
        db.close()


@app.put("/interactions/{interaction_id}", response_model=InteractionRead)
def update_interaction(interaction_id: int, payload: InteractionUpdate):
    db = SessionLocal()
    try:
        row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
        if not row:
            raise HTTPException(status_code=404, detail="Interaction not found")

        data = payload.model_dump(exclude_unset=True)
        if not data:
            raise HTTPException(status_code=400, detail="At least one field must be provided for update")
        
        for k, v in data.items():
            setattr(row, k, v)

        db.add(row)
        db.commit()
        db.refresh(row)
        return row
    finally:
        db.close()


_current_state = InteractionState()
_current_interaction_id: int | None = None


def _run_agent(message: str, forced_intent: str | None = None) -> InteractionState:
    global _current_state
    if not GROQ_API_KEY:
        raise HTTPException(
            status_code=500,
            detail="Missing GROQ_API_KEY. Set environment variable GROQ_API_KEY before starting the backend.",
        )
    if forced_intent is not None:
        _current_state.intent = forced_intent
    _current_state.last_user_message = message
    try:
        result = agent.invoke(_current_state)
        # Ensure the result is an InteractionState object
        # LangGraph may return a dict, so we need to convert it back
        if isinstance(result, dict):
            # Convert dict back to InteractionState
            result = InteractionState(**result)
        elif not isinstance(result, InteractionState):
            print(f"Warning: Agent returned {type(result)}, expected InteractionState. Using current state.")
            result = _current_state
        _current_state = result
        return result
    except Exception as e:
        print(f"Error running agent: {e}")
        # Return the current state if there's an error
        return _current_state


def _upsert_interaction_from_state(state: InteractionState) -> Interaction:
    """
    Save the current InteractionState into MySQL.
    On first /chat this creates a row; on later 'edit' calls it updates the same row.
    """
    global _current_interaction_id

    # Ensure state is an InteractionState object
    if not isinstance(state, InteractionState):
        print(f"Warning: Expected InteractionState but got {type(state)}. Creating default state.")
        state = InteractionState()

    db = SessionLocal()
    try:
        if _current_interaction_id is None or (state.intent or "log") == "log":
            row = Interaction(
                hcp_name=getattr(state, 'hcp_name', ''),
                date=getattr(state, 'date', datetime.utcnow().date().isoformat()),
                topics=getattr(state, 'topics', ''),
                sentiment=getattr(state, 'sentiment', ''),
                materials=getattr(state, 'materials', ''),
                summary=getattr(state, 'summary', ''),
                followup=getattr(state, 'followup', ''),
            )
            db.add(row)
            db.commit()
            db.refresh(row)
            _current_interaction_id = row.id
        else:
            row = db.query(Interaction).filter(Interaction.id == _current_interaction_id).first()
            if not row:
                raise HTTPException(status_code=404, detail="Current interaction not found")
            row.hcp_name = getattr(state, 'hcp_name', row.hcp_name)
            row.date = getattr(state, 'date', row.date) or row.date
            row.topics = getattr(state, 'topics', row.topics)
            row.sentiment = getattr(state, 'sentiment', row.sentiment)
            row.materials = getattr(state, 'materials', row.materials)
            row.summary = getattr(state, 'summary', row.summary)
            row.followup = getattr(state, 'followup', row.followup)
            db.add(row)
            db.commit()
            db.refresh(row)
        return row
    finally:
        db.close()


@app.post("/chat")
def chat(payload: dict):
    user_input = (payload or {}).get("message", "") or ""
    if not user_input.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(user_input) > 2000:  # Limit message length
        raise HTTPException(status_code=400, detail="Message too long")
    state = _run_agent(user_input)
    row = _upsert_interaction_from_state(state)
    # Ensure state is an InteractionState object for model_dump
    if not isinstance(state, InteractionState):
        print(f"Warning: Final state is not InteractionState, got {type(state)}. Using default state.")
        state = InteractionState()
    return {"id": row.id, **state.model_dump()}


@app.post("/log-interaction")
def log_interaction(payload: dict):
    user_input = (payload or {}).get("message", "") or ""
    if not user_input.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(user_input) > 2000:  # Limit message length
        raise HTTPException(status_code=400, detail="Message too long")
    state = _run_agent(user_input, forced_intent="log")
    row = _upsert_interaction_from_state(state)
    # Ensure state is an InteractionState object for model_dump
    if not isinstance(state, InteractionState):
        print(f"Warning: Final state is not InteractionState, got {type(state)}. Using default state.")
        state = InteractionState()
    return {"id": row.id, **state.model_dump()}


@app.post("/edit-interaction")
def edit_interaction(payload: dict):
    user_input = (payload or {}).get("message", "") or ""
    if not user_input.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(user_input) > 2000:  # Limit message length
        raise HTTPException(status_code=400, detail="Message too long")
    state = _run_agent(user_input, forced_intent="edit")
    row = _upsert_interaction_from_state(state)
    # Ensure state is an InteractionState object for model_dump
    if not isinstance(state, InteractionState):
        print(f"Warning: Final state is not InteractionState, got {type(state)}. Using default state.")
        state = InteractionState()
    return {"id": row.id, **state.model_dump()}


@app.post("/tools/summarize")
def summarize_via_tool(payload: dict):
    user_input = (payload or {}).get("message", "") or ""
    if not user_input.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(user_input) > 2000:  # Limit message length
        raise HTTPException(status_code=400, detail="Message too long")
    state = _run_agent(user_input, forced_intent="summarize")
    row = _upsert_interaction_from_state(state)
    # Ensure state is an InteractionState object for model_dump
    if not isinstance(state, InteractionState):
        print(f"Warning: Final state is not InteractionState, got {type(state)}. Using default state.")
        state = InteractionState()
    return {"id": row.id, **state.model_dump()}


@app.post("/tools/followup")
def followup_via_tool(payload: dict):
    user_input = (payload or {}).get("message", "") or ""
    if not user_input.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(user_input) > 2000:  # Limit message length
        raise HTTPException(status_code=400, detail="Message too long")
    state = _run_agent(user_input, forced_intent="followup")
    row = _upsert_interaction_from_state(state)
    # Ensure state is an InteractionState object for model_dump
    if not isinstance(state, InteractionState):
        print(f"Warning: Final state is not InteractionState, got {type(state)}. Using default state.")
        state = InteractionState()
    return {"id": row.id, **state.model_dump()}


@app.post("/tools/sentiment")
def sentiment_via_tool(payload: dict):
    user_input = (payload or {}).get("message", "") or ""
    if not user_input.strip():
        raise HTTPException(status_code=400, detail="Message cannot be empty")
    if len(user_input) > 2000:  # Limit message length
        raise HTTPException(status_code=400, detail="Message too long")
    state = _run_agent(user_input, forced_intent="sentiment")
    row = _upsert_interaction_from_state(state)
    # Ensure state is an InteractionState object for model_dump
    if not isinstance(state, InteractionState):
        print(f"Warning: Final state is not InteractionState, got {type(state)}. Using default state.")
        state = InteractionState()
    return {"id": row.id, **state.model_dump()}
