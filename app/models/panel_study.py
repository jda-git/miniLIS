"""
miniLIS — PanelStudy model.
"""
from datetime import datetime, timezone

from sqlalchemy import String, DateTime, Integer, ForeignKey, Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.utils.enums import PanelStatus, PanelOrigin


class PanelStudy(Base):
    __tablename__ = "panel_studies"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    sample_id: Mapped[int] = mapped_column(Integer, ForeignKey("samples.id"), nullable=False, index=True)
    panel_code: Mapped[str] = mapped_column(String(50), nullable=False)
    panel_name: Mapped[str] = mapped_column(String(200), nullable=False)
    origin_type: Mapped[str] = mapped_column(
        SAEnum(PanelOrigin), nullable=False, default=PanelOrigin.INITIAL_REQUEST
    )
    status: Mapped[str] = mapped_column(
        SAEnum(PanelStatus), nullable=False, default=PanelStatus.PENDIENTE
    )
    requested_by_user_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("users.id"), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    # Relationships
    sample = relationship("Sample", back_populates="panels")
