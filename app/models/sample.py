"""
miniLIS — Sample model.
"""
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Integer, ForeignKey, Boolean, Enum as SAEnum, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.utils.enums import SampleStatus


class Sample(Base):
    __tablename__ = "samples"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    internal_sample_number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    reception_datetime: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    sample_type: Mapped[str] = mapped_column(String(100), nullable=False)
    source_service: Mapped[str] = mapped_column(String(200), nullable=False, default="")
    observations: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        SAEnum(SampleStatus), nullable=False, default=SampleStatus.RECIBIDA, index=True
    )
    patient_id: Mapped[int] = mapped_column(Integer, ForeignKey("patients.id"), nullable=False)
    request_id: Mapped[int] = mapped_column(Integer, ForeignKey("clinical_requests.id"), nullable=False)
    has_incident: Mapped[bool] = mapped_column(Boolean, default=False)
    reported: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by_user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    patient = relationship("Patient", lazy="selectin")
    request = relationship("ClinicalRequest", back_populates="samples", lazy="selectin")
    panels = relationship("PanelStudy", back_populates="sample", lazy="selectin")
    report = relationship("Report", back_populates="sample", uselist=False, lazy="selectin")
    incidents = relationship("Incident", back_populates="sample", lazy="selectin")
