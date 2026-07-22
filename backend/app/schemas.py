"""Pydantic schemas for API request/response contracts."""
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProgramBase(BaseModel):
    name: str
    description: str
    address: str
    city: str
    state: str
    zip: str
    service_types: list[str]
    populations_served: list[str]
    substances_treated: list[str]
    insurance_accepted: list[str]
    languages: list[str]
    hours: str
    phone: str
    email: str
    website: str | None = None
    notes: str | None = None


class ProgramOut(ProgramBase):
    id: int
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class ProgramListOut(BaseModel):
    total: int
    programs: list[ProgramOut]


class MatchFilters(BaseModel):
    """Optional structured filters supplied by staff UI or parsed from query."""

    location_city: str | None = None
    location_state: str | None = None
    service_types: list[str] | None = None
    substances: list[str] | None = None
    insurance: list[str] | None = None
    languages: list[str] | None = None
    populations: list[str] | None = None


class MatchRequest(BaseModel):
    query: str = Field(..., min_length=3, description="Staff free-text description of client needs")
    filters: MatchFilters | None = None
    top_k: int = Field(default=8, ge=1, le=20)


class MatchExplanation(BaseModel):
    program: ProgramOut
    rank: int
    score: float
    explanation: str
    matched_needs: list[str]
    gaps: list[str]


class MatchResponse(BaseModel):
    query: str
    parsed_filters: dict[str, Any]
    clarifying_question: str | None = None
    matches: list[MatchExplanation]
    message: str | None = None


class ReferralCreate(BaseModel):
    program_id: int
    client_id: str | None = None
    client_name: str | None = None
    query_text: str | None = None
    match_explanation: str | None = None
    matched_needs: list[str] | None = None
    gaps: list[str] | None = None
    notes: str | None = None


class ReferralOut(BaseModel):
    id: int
    client_id: str
    client_name: str
    program_id: int
    program: ProgramOut | None = None
    query_text: str | None = None
    match_explanation: str | None = None
    matched_needs: list[str] | None = None
    gaps: list[str] | None = None
    notes: str | None = None
    created_at: datetime | None = None

    model_config = {"from_attributes": True}


class ReindexResponse(BaseModel):
    indexed: int
    message: str
