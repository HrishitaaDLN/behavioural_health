"""SQLAlchemy models for program directory and referral shortlists."""
from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Program(Base):
    __tablename__ = "programs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    address: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(2), nullable=False, index=True)
    zip: Mapped[str] = mapped_column(String(10), nullable=False)

    service_types: Mapped[list] = mapped_column(ARRAY(String), nullable=False, default=list)
    populations_served: Mapped[list] = mapped_column(ARRAY(String), nullable=False, default=list)
    substances_treated: Mapped[list] = mapped_column(ARRAY(String), nullable=False, default=list)
    insurance_accepted: Mapped[list] = mapped_column(ARRAY(String), nullable=False, default=list)
    languages: Mapped[list] = mapped_column(ARRAY(String), nullable=False, default=list)

    hours: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str] = mapped_column(String(50), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    website: Mapped[str] = mapped_column(String(255), nullable=True)

    # Extra unstructured tags for messy realism
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class Referral(Base):
    __tablename__ = "referrals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    # Synthetic client identifiers only — never real PHI
    client_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    client_name: Mapped[str] = mapped_column(String(255), nullable=False)
    program_id: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    query_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    match_explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    matched_needs: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    gaps: Mapped[list | None] = mapped_column(JSONB, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
