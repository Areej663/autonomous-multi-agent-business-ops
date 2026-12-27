from datetime import datetime, timezone

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

load_dotenv()

from . import models, schemas  # noqa: E402
from .config import get_settings  # noqa: E402
from .database import engine, get_db, init_db  # noqa: E402
from .llm import LLMError, LLMNotConfigured, provider_status  # noqa: E402
from .planning import run_planning  # noqa: E402

VERSION = "Phase 1 foundation v0.1.0"
app = FastAPI(title="Autonomous Multi-Agent Business Operations System", version="0.1.0")

_settings = get_settings()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in _settings.cors_origins.split(",") if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/health")
def health():
    settings = get_settings()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return {
        "status": "running",
        "version": VERSION,
        "database": {"kind": settings.db_kind, "connected": db_ok},
        "llm": provider_status(settings),
        "agents_planned": ["orchestrator", "research", "data_analyst", "planning", "report_writer", "qa"],
        "agents_active_phase1": ["planning"],
    }


@app.post("/goals", response_model=schemas.GoalOut, status_code=201)
def create_goal(payload: schemas.GoalCreate, db: Session = Depends(get_db)):
    if not payload.title.strip():
        raise HTTPException(422, "Goal title is required.")
    goal = models.Goal(title=payload.title.strip(), description=payload.description, status="created")
    db.add(goal)
    db.commit()
    db.refresh(goal)
    return goal


@app.get("/goals", response_model=list[schemas.GoalOut])
def list_goals(db: Session = Depends(get_db)):
    return db.query(models.Goal).order_by(models.Goal.id.desc()).all()


@app.get("/goals/{goal_id}", response_model=schemas.GoalOut)
def get_goal(goal_id: int, db: Session = Depends(get_db)):
    goal = db.get(models.Goal, goal_id)
    if not goal:
        raise HTTPException(404, "Goal not found.")
    return goal


@app.post("/goals/{goal_id}/plan", response_model=schemas.GoalOut)
def plan_goal(goal_id: int, db: Session = Depends(get_db)):
    """Run the real Planning Agent (LangGraph + LLM) for this goal."""
    goal = db.get(models.Goal, goal_id)
    if not goal:
        raise HTTPException(404, "Goal not found.")
    settings = get_settings()
    run = models.AgentRun(
        goal_id=goal.id, agent_name="planning", status="running",
        input_summary=goal.title,
    )
    goal.status = "planning"
    db.add(run)
    db.commit()
    try:
        tasks = run_planning(settings, goal.title, goal.description)
    except LLMNotConfigured as e:
        run.status, run.error = "failed", str(e)
        run.finished_at = datetime.now(timezone.utc)
        goal.status = "failed"
        db.commit()
        raise HTTPException(503, str(e))
    except LLMError as e:
        run.status, run.error = "failed", str(e)
        run.finished_at = datetime.now(timezone.utc)
        goal.status = "failed"
        db.commit()
        raise HTTPException(502, str(e))

    db.query(models.Task).filter(models.Task.goal_id == goal.id).delete()
    for i, t in enumerate(tasks):
        db.add(models.Task(goal_id=goal.id, sort_order=i, **t))
    run.status = "completed"
    run.output_summary = f"Created {len(tasks)} tasks."
    run.finished_at = datetime.now(timezone.utc)
    goal.status = "planned"
    db.commit()
    db.refresh(goal)
    return goal
