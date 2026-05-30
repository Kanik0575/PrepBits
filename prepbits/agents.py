from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from prepbits import db
from prepbits.graph import run_planner_graph
from prepbits.llm import generate
from prepbits.services.sm2 import ReviewState, schedule_review


DIFFICULTY_WEIGHT = {"Easy": 1, "Medium": 2, "Hard": 3}


def _problem_score(problem: dict[str, Any]) -> tuple:
    due = (problem["due_at"] or "") <= db.utc_now()
    weak = problem["last_quality"] if problem["last_quality"] is not None else 3
    unsolved_bonus = 0 if problem["status"] == "solved" else -1
    return (not due, weak, unsolved_bonus, DIFFICULTY_WEIGHT.get(problem["difficulty"], 2), problem["attempts"])


async def daily_plan(minutes: int = 90, intensity: str = "balanced") -> dict[str, Any]:
    planner_state = run_planner_graph(minutes, intensity)
    ranked = planner_state["ranked"]
    easy = [p for p in ranked if p["difficulty"] == "Easy"]
    medium = [p for p in ranked if p["difficulty"] == "Medium"]
    hard = [p for p in ranked if p["difficulty"] == "Hard"]

    picks = []
    if easy:
        picks.append({"slot": "Warm-up", "minutes": 15, "problem": easy[0]})
    if medium:
        picks.append({"slot": "Deep work", "minutes": min(45, max(25, minutes - 35)), "problem": medium[0]})
    if hard and intensity == "aggressive":
        picks.append({"slot": "Stretch", "minutes": 35, "problem": hard[0]})
    elif len(medium) > 1:
        picks.append({"slot": "Pattern reinforcement", "minutes": 25, "problem": medium[1]})

    weak_topics = db.dashboard_stats()["weak"][:5]
    prompt = f"""
    Create a sharp DSA study plan for {minutes} minutes.
    Intensity: {intensity}
    Selected problems: {[p['problem']['title'] for p in picks]}
    Weak signals: {[(p['title'], p['topic'], p['last_quality'], p['attempts']) for p in weak_topics]}
    Give concise interview-style instructions and what to write after each solve.
    """
    result = await generate(prompt)
    return {"provider": result.provider, "picks": picks, "coach_note": result.text}


async def tutor(problem_id: int | None, question: str) -> dict[str, Any]:
    problem = db.get_problem(problem_id) if problem_id else None
    topic = problem["topic"] if problem else None
    notes = db.search_notes(question, topic=topic)
    prompt = f"""
    Problem: {problem if problem else 'General DSA question'}
    Student question: {question}
    Relevant notes: {notes}

    Explain like a senior engineer mentor. Use hints first. Include invariant,
    complexity, and one edge case. Avoid giving full code unless asked.
    """
    result = await generate(prompt)
    session = db.save_session("tutor", question, result.text)
    return {"provider": result.provider, "answer": result.text, "notes": notes, "session": session}


async def review_code(problem_id: int | None, code: str, language: str = "python") -> dict[str, Any]:
    problem = db.get_problem(problem_id) if problem_id else None
    prompt = f"""
    Review this {language} solution for an interview.
    Problem context: {problem}
    Code:
    ```{language}
    {code}
    ```

    Return:
    - Correctness read
    - Time and space complexity
    - Edge cases
    - Cleaner approach if any
    - One interviewer follow-up
    """
    result = await generate(prompt)
    session = db.save_session("reviewer", code[:5000], result.text)
    return {"provider": result.provider, "review": result.text, "session": session}


async def quiz(topic: str = "Arrays", level: str = "Medium") -> dict[str, Any]:
    candidates = [p for p in db.list_problems() if p["topic"].lower() == topic.lower()]
    target = sorted(candidates, key=_problem_score)[0] if candidates else None
    prompt = f"""
    Run a mock interview drill.
    Topic: {topic}
    Level: {level}
    Target problem: {target}

    Ask 5 progressive questions. Include hints and what a strong answer sounds like.
    """
    result = await generate(prompt)
    session = db.save_session("quizzer", f"{topic}:{level}", result.text)
    return {"provider": result.provider, "problem": target, "quiz": result.text, "session": session}


def mark_attempt(problem_id: int, quality: int, notes: str = "") -> dict[str, Any]:
    problem = db.get_problem(problem_id)
    if not problem:
        raise ValueError("Problem not found")
    state = ReviewState(
        repetitions=problem["repetitions"] or 0,
        interval_days=problem["interval_days"] or 0,
        ease_factor=problem["ease_factor"] or 2.5,
    )
    schedule = schedule_review(state, quality)
    patch = {
        **schedule,
        "attempts": (problem["attempts"] or 0) + 1,
        "solved_count": (problem["solved_count"] or 0) + int(quality >= 4),
        "status": "solved" if quality >= 4 else "learning",
        "last_attempt_at": datetime.now(timezone.utc).isoformat(),
        "weak_notes": notes or problem.get("weak_notes") or "",
    }
    return db.update_review(problem_id, patch)


def memory_report() -> dict[str, Any]:
    stats = db.dashboard_stats()
    weak_topics = sorted(stats["topics"], key=lambda t: (t["solved"] / t["total"], -t["due"]))[:5]
    return {
        "summary": stats,
        "weak_topics": weak_topics,
        "recent_sessions": db.recent_sessions(),
        "recommendation": "Prioritize due reviews, then the weakest topic with a medium problem, then one verbal mock interview.",
    }
