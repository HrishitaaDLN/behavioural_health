"""LangGraph agent state for the referral matching pipeline."""
from __future__ import annotations

from typing import Any, TypedDict


class MatchState(TypedDict, total=False):
    # Inputs
    query: str
    staff_filters: dict[str, Any]  # optional UI filters
    top_k: int

    # parse_needs outputs
    parsed_filters: dict[str, Any]
    clarifying_question: str | None
    needs_summary: str

    # retrieve outputs
    candidate_ids: list[int]
    structured_ids: list[int]
    semantic_hits: list[dict[str, Any]]
    candidate_programs: list[dict[str, Any]]

    # rank_and_explain outputs
    matches: list[dict[str, Any]]
    message: str | None
