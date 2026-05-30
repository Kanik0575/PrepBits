from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from prepbits.services.seed import SEED_NOTES, SEED_PROBLEMS


ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "prepbits.db"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def rows(cursor: sqlite3.Cursor) -> list[dict[str, Any]]:
    return [dict(row) for row in cursor.fetchall()]


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS problems (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                topic TEXT NOT NULL,
                difficulty TEXT NOT NULL,
                url TEXT,
                pattern TEXT,
                hint TEXT,
                source TEXT DEFAULT 'Striver-inspired seed',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS reviews (
                problem_id INTEGER PRIMARY KEY,
                status TEXT DEFAULT 'new',
                attempts INTEGER DEFAULT 0,
                solved_count INTEGER DEFAULT 0,
                last_quality INTEGER DEFAULT NULL,
                repetitions INTEGER DEFAULT 0,
                interval_days INTEGER DEFAULT 0,
                ease_factor REAL DEFAULT 2.5,
                due_at TEXT DEFAULT NULL,
                last_attempt_at TEXT DEFAULT NULL,
                weak_notes TEXT DEFAULT '',
                FOREIGN KEY(problem_id) REFERENCES problems(id) ON DELETE CASCADE
            );

            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                topic TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                prompt TEXT NOT NULL,
                response TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                kind TEXT NOT NULL,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        existing = conn.execute("SELECT COUNT(*) AS count FROM problems").fetchone()["count"]
        if existing == 0:
            conn.executemany(
                """
                INSERT INTO problems (title, topic, difficulty, url, pattern, hint, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [(*problem, utc_now()) for problem in SEED_PROBLEMS],
            )
            conn.execute(
                """
                INSERT INTO reviews (problem_id, due_at)
                SELECT id, ? FROM problems
                """,
                (utc_now(),),
            )

        note_count = conn.execute("SELECT COUNT(*) AS count FROM notes").fetchone()["count"]
        if note_count == 0:
            conn.executemany(
                "INSERT INTO notes (topic, title, body, created_at) VALUES (?, ?, ?, ?)",
                [(*note, utc_now()) for note in SEED_NOTES],
            )


def list_problems() -> list[dict[str, Any]]:
    with connect() as conn:
        return rows(
            conn.execute(
                """
                SELECT p.*, r.status, r.attempts, r.solved_count, r.last_quality,
                       r.repetitions, r.interval_days, r.ease_factor, r.due_at,
                       r.last_attempt_at, r.weak_notes
                FROM problems p
                JOIN reviews r ON r.problem_id = p.id
                ORDER BY p.topic, p.difficulty, p.title
                """
            )
        )


def get_problem(problem_id: int) -> dict[str, Any] | None:
    with connect() as conn:
        row = conn.execute(
            """
            SELECT p.*, r.status, r.attempts, r.solved_count, r.last_quality,
                   r.repetitions, r.interval_days, r.ease_factor, r.due_at,
                   r.last_attempt_at, r.weak_notes
            FROM problems p
            JOIN reviews r ON r.problem_id = p.id
            WHERE p.id = ?
            """,
            (problem_id,),
        ).fetchone()
        return dict(row) if row else None


def update_review(problem_id: int, patch: dict[str, Any]) -> dict[str, Any]:
    allowed = {
        "status",
        "attempts",
        "solved_count",
        "last_quality",
        "repetitions",
        "interval_days",
        "ease_factor",
        "due_at",
        "last_attempt_at",
        "weak_notes",
    }
    keys = [key for key in patch if key in allowed]
    if not keys:
        return get_problem(problem_id) or {}
    assignments = ", ".join(f"{key} = ?" for key in keys)
    values = [patch[key] for key in keys]
    with connect() as conn:
        conn.execute(f"UPDATE reviews SET {assignments} WHERE problem_id = ?", [*values, problem_id])
    return get_problem(problem_id) or {}


def dashboard_stats() -> dict[str, Any]:
    problems = list_problems()
    total = len(problems)
    solved = len([p for p in problems if p["status"] == "solved"])
    due = len([p for p in problems if (p["due_at"] or "") <= utc_now()])
    weak = sorted(
        problems,
        key=lambda p: (
            p["last_quality"] is None,
            p["last_quality"] if p["last_quality"] is not None else 9,
            -p["attempts"],
        ),
    )[:8]
    by_topic: dict[str, dict[str, int]] = {}
    for problem in problems:
        topic = problem["topic"]
        by_topic.setdefault(topic, {"total": 0, "solved": 0, "due": 0})
        by_topic[topic]["total"] += 1
        by_topic[topic]["solved"] += int(problem["status"] == "solved")
        by_topic[topic]["due"] += int((problem["due_at"] or "") <= utc_now())
    return {
        "total": total,
        "solved": solved,
        "due": due,
        "mastery": round((solved / total) * 100, 1) if total else 0,
        "topics": [{"topic": topic, **stats} for topic, stats in sorted(by_topic.items())],
        "weak": weak,
    }


def search_notes(query: str, topic: str | None = None, limit: int = 6) -> list[dict[str, Any]]:
    query_terms = [term.lower() for term in query.split() if len(term) > 2]
    with connect() as conn:
        candidates = rows(conn.execute("SELECT * FROM notes"))
    scored = []
    for note in candidates:
        text = f"{note['topic']} {note['title']} {note['body']}".lower()
        score = sum(text.count(term) for term in query_terms)
        if topic and topic.lower() == note["topic"].lower():
            score += 3
        if score:
            scored.append((score, note))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [note for _, note in scored[:limit]]


def save_session(kind: str, prompt: str, response: str) -> dict[str, Any]:
    with connect() as conn:
        cursor = conn.execute(
            "INSERT INTO sessions (kind, prompt, response, created_at) VALUES (?, ?, ?, ?)",
            (kind, prompt, response, utc_now()),
        )
        row = conn.execute("SELECT * FROM sessions WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return dict(row)


def recent_sessions(limit: int = 12) -> list[dict[str, Any]]:
    with connect() as conn:
        return rows(conn.execute("SELECT * FROM sessions ORDER BY id DESC LIMIT ?", (limit,)))


def add_problem(payload: dict[str, Any]) -> dict[str, Any]:
    with connect() as conn:
        cursor = conn.execute(
            """
            INSERT INTO problems (title, topic, difficulty, url, pattern, hint, source, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["title"],
                payload.get("topic", "Custom"),
                payload.get("difficulty", "Medium"),
                payload.get("url", ""),
                payload.get("pattern", ""),
                payload.get("hint", ""),
                payload.get("source", "Custom"),
                utc_now(),
            ),
        )
        problem_id = cursor.lastrowid
        conn.execute("INSERT INTO reviews (problem_id, due_at) VALUES (?, ?)", (problem_id, utc_now()))
    return get_problem(problem_id) or {}

