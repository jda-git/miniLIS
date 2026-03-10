"""
miniLIS — ClinicalRequest model.
"""
from datetime import datetime, timezone, date

from sqlalchemy import String, DateTime, Date, Integer, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.utils.enums import Priority


class ClinicalRequest(Base):
    __tablename__ = "clinical_requests"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    internal_request_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    request_date: Mapped[date] = mapped_column(Date, nullable=False)
    requesting_service: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    requesting_physician: Mapped[str | None] = mapped_column(String(200), nullable=True)
    clinical_suspicion: Mapped[str] = mapped_column(String(500), nullable=False, default="")
    priority: Mapped[str] = mapped_column(SAEnum(Priority), nullable=False, default=Priority.NORMAL)
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    patient = relationship("Patient", back_populates="requests", lazy="selectin")
    samples = relationship("Sample", back_populates="request", lazy="selectin")
