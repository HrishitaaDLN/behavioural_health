"""
LangGraph orchestration: parse_needs → retrieve → rank_and_explain.

Usage:
    result = run_match_agent(db, query="...", staff_filters={...}, top_k=8)
"""
from __future__ import annotations

from typing import Any

from langgraph.graph import END, StateGraph
from sqlalchemy.orm import Session

from app.agent.nodes import parse_needs, rank_and_explain, retrieve
from app.agent.state import MatchState


def _build_graph():
    graph = StateGraph(MatchState)

    graph.add_node("parse_needs", parse_needs)
    # retrieve needs db — wrapped at invoke time
    graph.add_node("retrieve", lambda state: state)  # placeholder replaced in factory
    graph.add_node("rank_and_explain", rank_and_explain)

    graph.set_entry_point("parse_needs")
    graph.add_edge("parse_needs", "retrieve")
    graph.add_edge("retrieve", "rank_and_explain")
    graph.add_edge("rank_and_explain", END)

    return graph


def build_match_graph(db: Session):
    """Compile a graph with DB-bound retrieve node."""

    def retrieve_node(state: MatchState) -> dict[str, Any]:
        return retrieve(state, db)

    graph = StateGraph(MatchState)
    graph.add_node("parse_needs", parse_needs)
    graph.add_node("retrieve", retrieve_node)
    graph.add_node("rank_and_explain", rank_and_explain)

    graph.set_entry_point("parse_needs")
    graph.add_edge("parse_needs", "retrieve")
    graph.add_edge("retrieve", "rank_and_explain")
    graph.add_edge("rank_and_explain", END)

    return graph.compile()


def run_match_agent(
    db: Session,
    query: str,
    staff_filters: dict[str, Any] | None = None,
    top_k: int = 8,
) -> MatchState:
    """Run the full matching pipeline and return final state."""
    app = build_match_graph(db)
    initial: MatchState = {
        "query": query,
        "staff_filters": staff_filters or {},
        "top_k": top_k,
    }
    return app.invoke(initial)
