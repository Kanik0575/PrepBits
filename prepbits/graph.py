from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from prepbits import db


class PlannerState(TypedDict, total=False):
    minutes: int
    intensity: str
    problems: list[dict[str, Any]]
    stats: dict[str, Any]
    ranked: list[dict[str, Any]]


DIFFICULTY_WEIGHT = {"Easy": 1, "Medium": 2, "Hard": 3}


def _score(problem: dict[str, Any]) -> tuple:
    due = (problem["due_at"] or "") <= db.utc_now()
    weak = problem["last_quality"] if problem["last_quality"] is not None else 3
    unsolved_bonus = 0 if problem["status"] == "solved" else -1
    return (not due, weak, unsolved_bonus, DIFFICULTY_WEIGHT.get(problem["difficulty"], 2), problem["attempts"])


def load_memory(state: PlannerState) -> PlannerState:
    return {**state, "problems": db.list_problems(), "stats": db.dashboard_stats()}


def rank_queue(state: PlannerState) -> PlannerState:
    return {**state, "ranked": sorted(state["problems"], key=_score)}


def build_planner_graph():
    graph = StateGraph(PlannerState)
    graph.add_node("load_memory", load_memory)
    graph.add_node("rank_queue", rank_queue)
    graph.add_edge(START, "load_memory")
    graph.add_edge("load_memory", "rank_queue")
    graph.add_edge("rank_queue", END)
    return graph.compile()


PLANNER_GRAPH = build_planner_graph()


def run_planner_graph(minutes: int, intensity: str) -> PlannerState:
    return PLANNER_GRAPH.invoke({"minutes": minutes, "intensity": intensity})

