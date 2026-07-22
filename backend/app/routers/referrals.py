"""Referral shortlist endpoints — synthetic client IDs only."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Program, Referral
from app.schemas import ProgramOut, ReferralCreate, ReferralOut

router = APIRouter(prefix="/referrals", tags=["referrals"])
settings = get_settings()


def _to_out(ref: Referral, program: Program | None) -> ReferralOut:
    return ReferralOut(
        id=ref.id,
        client_id=ref.client_id,
        client_name=ref.client_name,
        program_id=ref.program_id,
        program=ProgramOut.model_validate(program) if program else None,
        query_text=ref.query_text,
        match_explanation=ref.match_explanation,
        matched_needs=ref.matched_needs,
        gaps=ref.gaps,
        notes=ref.notes,
        created_at=ref.created_at,
    )


@router.get("", response_model=list[ReferralOut])
def list_referrals(
    client_id: str | None = Query(None, description="Synthetic client id"),
    db: Session = Depends(get_db),
):
    cid = client_id or settings.default_client_id
    refs = (
        db.query(Referral)
        .filter(Referral.client_id == cid)
        .order_by(Referral.created_at.desc())
        .all()
    )
    program_ids = [r.program_id for r in refs]
    programs = {}
    if program_ids:
        for p in db.query(Program).filter(Program.id.in_(program_ids)).all():
            programs[p.id] = p
    return [_to_out(r, programs.get(r.program_id)) for r in refs]


@router.post("", response_model=ReferralOut, status_code=201)
def create_referral(body: ReferralCreate, db: Session = Depends(get_db)):
    program = db.query(Program).filter(Program.id == body.program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")

    client_id = body.client_id or settings.default_client_id
    client_name = body.client_name or settings.default_client_name

    # Avoid duplicate shortlist entries for same client+program
    existing = (
        db.query(Referral)
        .filter(Referral.client_id == client_id, Referral.program_id == body.program_id)
        .first()
    )
    if existing:
        return _to_out(existing, program)

    ref = Referral(
        client_id=client_id,
        client_name=client_name,
        program_id=body.program_id,
        query_text=body.query_text,
        match_explanation=body.match_explanation,
        matched_needs=body.matched_needs,
        gaps=body.gaps,
        notes=body.notes,
    )
    db.add(ref)
    db.commit()
    db.refresh(ref)
    return _to_out(ref, program)


@router.delete("/{referral_id}", status_code=204)
def delete_referral(referral_id: int, db: Session = Depends(get_db)):
    ref = db.query(Referral).filter(Referral.id == referral_id).first()
    if not ref:
        raise HTTPException(status_code=404, detail="Referral not found")
    db.delete(ref)
    db.commit()
    return None
