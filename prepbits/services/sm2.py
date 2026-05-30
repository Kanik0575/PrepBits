from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


@dataclass
class ReviewState:
    repetitions: int = 0
    interval_days: int = 0
    ease_factor: float = 2.5


def schedule_review(state: ReviewState, quality: int, now: datetime | None = None) -> dict:
    """SM-2 spaced repetition scheduling.

    quality is 0-5:
    0 complete blackout, 3 barely solved, 5 instant clean solve.
    """
    now = now or datetime.now(timezone.utc)
    quality = max(0, min(5, int(quality)))

    if quality < 3:
        repetitions = 0
        interval = 1
    else:
        repetitions = state.repetitions + 1
        if repetitions == 1:
            interval = 1
        elif repetitions == 2:
            interval = 6
        else:
            interval = round(state.interval_days * state.ease_factor)

    ease = state.ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
    ease = max(1.3, ease)
    due_at = now + timedelta(days=interval)
    return {
        "repetitions": repetitions,
        "interval_days": interval,
        "ease_factor": round(ease, 2),
        "due_at": due_at.isoformat(),
        "last_quality": quality,
    }

