from __future__ import annotations

import asyncio

from mcp.server.fastmcp import FastMCP

from prepbits import agents, db


mcp = FastMCP("PrepBits")


@mcp.tool()
def prepbits_memory_report() -> dict:
    """Return PrepBits progress, weak topics, and recent agent sessions."""
    db.init_db()
    return agents.memory_report()


@mcp.tool()
def prepbits_problem_list(topic: str = "") -> list[dict]:
    """List tracked DSA problems, optionally filtered by topic."""
    db.init_db()
    problems = db.list_problems()
    if topic:
        problems = [p for p in problems if p["topic"].lower() == topic.lower()]
    return problems[:80]


@mcp.tool()
def prepbits_mark_attempt(problem_id: int, quality: int, notes: str = "") -> dict:
    """Save an SM-2 review attempt for a problem."""
    db.init_db()
    return agents.mark_attempt(problem_id, quality, notes)


@mcp.tool()
def prepbits_daily_plan(minutes: int = 90, intensity: str = "balanced") -> dict:
    """Generate today's DSA plan using PrepBits memory."""
    db.init_db()
    return asyncio.run(agents.daily_plan(minutes, intensity))


if __name__ == "__main__":
    mcp.run()

