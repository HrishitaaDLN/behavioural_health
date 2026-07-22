"""
Behavioral Health Referral Resource-Matching API

Staff-facing operational tool for routing clients to treatment resources.
Does NOT diagnose, assess risk, or provide clinical advice.
All client data is synthetic.
"""
from contextlib import asynccontextmanager
import logging

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import Program
from app.routers import match, programs, referrals
from app.schemas import ReindexResponse
from app.services.chroma_service import chroma_service

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


def _reindex_from_db() -> int:
    db = SessionLocal()
    try:
        rows = db.query(Program).order_by(Program.id).all()
        docs = [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "address": p.address,
                "city": p.city,
                "state": p.state,
                "zip": p.zip,
                "service_types": list(p.service_types or []),
                "populations_served": list(p.populations_served or []),
                "substances_treated": list(p.substances_treated or []),
                "insurance_accepted": list(p.insurance_accepted or []),
                "languages": list(p.languages or []),
                "hours": p.hours,
                "phone": p.phone,
                "email": p.email,
                "website": p.website,
                "notes": p.notes,
            }
            for p in rows
        ]
        if not docs:
            return 0
        return chroma_service.index_programs(docs, reset=True)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        count = SessionLocal().query(Program).count()
        if count > 0:
            indexed = _reindex_from_db()
            logger.info("Startup reindex: %s programs into ChromaDB", indexed)
        else:
            logger.info("No programs in DB yet — run: python -m scripts.seed")
    except Exception as exc:
        logger.warning("Startup reindex skipped: %s", exc)
    yield


app = FastAPI(
    title="Behavioral Health Referral Matcher",
    description=(
        "Staff-facing resource-matching assistant. Routes to treatment programs only. "
        "Not for diagnosis, risk assessment, or clinical advice. Synthetic data only."
    ),
    version="1.0.0",
    lifespan=lifespan,
)

origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins or ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(match.router)
app.include_router(programs.router)
app.include_router(referrals.router)


@app.get("/health")
def health():
    return {
        "status": "ok",
        "disclaimer": (
            "Resource routing only — not clinical advice. All client data must be synthetic."
        ),
    }


@app.post("/reindex", response_model=ReindexResponse)
def reindex(db: Session = Depends(get_db)):
    """Rebuild ChromaDB index from the Postgres program directory."""
    rows = db.query(Program).order_by(Program.id).all()
    docs = [
        {
            "id": p.id,
            "name": p.name,
            "description": p.description,
            "address": p.address,
            "city": p.city,
            "state": p.state,
            "zip": p.zip,
            "service_types": list(p.service_types or []),
            "populations_served": list(p.populations_served or []),
            "substances_treated": list(p.substances_treated or []),
            "insurance_accepted": list(p.insurance_accepted or []),
            "languages": list(p.languages or []),
            "hours": p.hours,
            "phone": p.phone,
            "email": p.email,
            "website": p.website,
            "notes": p.notes,
        }
        for p in rows
    ]
    indexed = chroma_service.index_programs(docs, reset=True) if docs else 0
    return ReindexResponse(
        indexed=indexed,
        message=f"Re-indexed {indexed} programs into ChromaDB.",
    )


@app.get("/meta/filters")
def filter_options():
    """Canonical filter values for the frontend controls."""
    return {
        "states": ["IL", "WI", "IN", "MI", "MN", "MO", "OH"],
        "service_types": [
            "outpatient",
            "intensive outpatient",
            "inpatient",
            "residential",
            "detox",
            "MAT",
            "counseling",
            "group therapy",
            "family therapy",
            "telehealth",
            "peer support",
        ],
        "insurance": [
            "Medicaid",
            "Medicare",
            "private",
            "sliding scale",
            "uninsured",
            "Tricare",
        ],
        "languages": [
            "English",
            "Spanish",
            "Mandarin",
            "Polish",
            "Arabic",
            "ASL",
            "Hindi",
            "Vietnamese",
        ],
        "substances": [
            "opioids",
            "alcohol",
            "stimulants",
            "cannabis",
            "benzodiazepines",
            "tobacco",
            "polysubstance",
        ],
        "populations": [
            "adults",
            "adolescents",
            "veterans",
            "pregnant women",
            "LGBTQ+",
            "older adults",
            "co-occurring disorders",
            "criminal justice involved",
        ],
        "default_client": {
            "id": settings.default_client_id,
            "name": settings.default_client_name,
        },
    }
