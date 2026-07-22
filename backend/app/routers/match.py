"""Match endpoint — runs the LangGraph referral matching agent."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agent.graph import run_match_agent
from app.database import get_db
from app.schemas import MatchExplanation, MatchRequest, MatchResponse, ProgramOut

router = APIRouter(tags=["match"])


@router.post("/match", response_model=MatchResponse)
def match_programs(body: MatchRequest, db: Session = Depends(get_db)):
    staff_filters = body.filters.model_dump(exclude_none=True) if body.filters else {}
    result = run_match_agent(
        db=db,
        query=body.query,
        staff_filters=staff_filters,
        top_k=body.top_k,
    )

    matches: list[MatchExplanation] = []
    for m in result.get("matches") or []:
        prog = m["program"]
        matches.append(
            MatchExplanation(
                program=ProgramOut(**prog),
                rank=m["rank"],
                score=m["score"],
                explanation=m["explanation"],
                matched_needs=m.get("matched_needs") or [],
                gaps=m.get("gaps") or [],
            )
        )

    return MatchResponse(
        query=body.query,
        parsed_filters=result.get("parsed_filters") or {},
        clarifying_question=result.get("clarifying_question"),
        matches=matches,
        message=result.get("message"),
    )
