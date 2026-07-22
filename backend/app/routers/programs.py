"""Program directory browse endpoints."""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Program
from app.schemas import ProgramListOut, ProgramOut

router = APIRouter(prefix="/programs", tags=["programs"])


@router.get("", response_model=ProgramListOut)
def list_programs(
    state: str | None = None,
    city: str | None = None,
    insurance: str | None = Query(None, description="Comma-separated insurance values"),
    language: str | None = Query(None, description="Comma-separated languages"),
    service_type: str | None = Query(None, description="Comma-separated service types"),
    substance: str | None = Query(None, description="Comma-separated substances"),
    population: str | None = Query(None, description="Comma-separated populations"),
    q: str | None = Query(None, description="Name/description search"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    query = db.query(Program)
    if state:
        query = query.filter(Program.state == state.upper())
    if city:
        query = query.filter(Program.city.ilike(city))
    if insurance:
        vals = [v.strip() for v in insurance.split(",") if v.strip()]
        if vals:
            query = query.filter(Program.insurance_accepted.overlap(vals))
    if language:
        vals = [v.strip() for v in language.split(",") if v.strip()]
        if vals:
            query = query.filter(Program.languages.overlap(vals))
    if service_type:
        vals = [v.strip() for v in service_type.split(",") if v.strip()]
        if vals:
            query = query.filter(Program.service_types.overlap(vals))
    if substance:
        vals = [v.strip() for v in substance.split(",") if v.strip()]
        if vals:
            query = query.filter(Program.substances_treated.overlap(vals))
    if population:
        vals = [v.strip() for v in population.split(",") if v.strip()]
        if vals:
            query = query.filter(Program.populations_served.overlap(vals))
    if q:
        like = f"%{q}%"
        query = query.filter(
            (Program.name.ilike(like)) | (Program.description.ilike(like))
        )

    total = query.count()
    rows = query.order_by(Program.name).offset(skip).limit(limit).all()
    return ProgramListOut(total=total, programs=rows)


@router.get("/{program_id}", response_model=ProgramOut)
def get_program(program_id: int, db: Session = Depends(get_db)):
    program = db.query(Program).filter(Program.id == program_id).first()
    if not program:
        raise HTTPException(status_code=404, detail="Program not found")
    return program
