from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from prepbits import agents, db
from prepbits.llm import provider_status


load_dotenv()

APP_DIR = Path(__file__).parent
STATIC_DIR = APP_DIR / "static"

app = FastAPI(
    title="PrepBits",
    description="Local-first AI DSA mentor with planner, tutor, reviewer, quizzer, and memory agents.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class PlanRequest(BaseModel):
    minutes: int = Field(default=90, ge=20, le=240)
    intensity: str = Field(default="balanced", pattern="^(calm|balanced|aggressive)$")


class TutorRequest(BaseModel):
    problem_id: int | None = None
    question: str = Field(min_length=3)


class ReviewRequest(BaseModel):
    problem_id: int | None = None
    code: str = Field(min_length=3)
    language: str = "python"


class QuizRequest(BaseModel):
    topic: str = "Arrays"
    level: str = "Medium"


class AttemptRequest(BaseModel):
    quality: int = Field(ge=0, le=5)
    notes: str = ""


class ProblemRequest(BaseModel):
    title: str = Field(min_length=2)
    topic: str = "Custom"
    difficulty: str = "Medium"
    url: str = ""
    pattern: str = ""
    hint: str = ""
    source: str = "Custom"


@app.on_event("startup")
def startup() -> None:
    db.init_db()


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "provider": provider_status(), "db": str(db.DB_PATH)}


@app.get("/api/problems")
def problems() -> list[dict[str, Any]]:
    return db.list_problems()


@app.post("/api/problems")
def create_problem(payload: ProblemRequest) -> dict[str, Any]:
    return db.add_problem(payload.model_dump())


@app.get("/api/problems/{problem_id}")
def problem(problem_id: int) -> dict[str, Any]:
    row = db.get_problem(problem_id)
    if not row:
        raise HTTPException(status_code=404, detail="Problem not found")
    return row


@app.get("/api/dashboard")
def dashboard() -> dict[str, Any]:
    return db.dashboard_stats()


@app.post("/api/plan")
async def plan(payload: PlanRequest) -> dict[str, Any]:
    return await agents.daily_plan(payload.minutes, payload.intensity)


@app.post("/api/tutor")
async def tutor(payload: TutorRequest) -> dict[str, Any]:
    return await agents.tutor(payload.problem_id, payload.question)


@app.post("/api/review")
async def review(payload: ReviewRequest) -> dict[str, Any]:
    return await agents.review_code(payload.problem_id, payload.code, payload.language)


@app.post("/api/quiz")
async def quiz(payload: QuizRequest) -> dict[str, Any]:
    return await agents.quiz(payload.topic, payload.level)


@app.post("/api/problems/{problem_id}/attempt")
def attempt(problem_id: int, payload: AttemptRequest) -> dict[str, Any]:
    try:
        return agents.mark_attempt(problem_id, payload.quality, payload.notes)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.get("/api/memory")
def memory() -> dict[str, Any]:
    return agents.memory_report()


@app.get("/api/config")
def config() -> dict[str, Any]:
    return {
        "provider": provider_status(),
        "env_path": str(Path.cwd() / ".env"),
        "telegram_enabled": bool(os.getenv("TELEGRAM_BOT_TOKEN") and os.getenv("TELEGRAM_CHAT_ID")),
    }

