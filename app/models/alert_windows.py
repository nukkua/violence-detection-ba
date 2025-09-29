import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Float, Boolean, Integer, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

class AlertWindowORM(Base):
    __tablename__ = "alert_windows"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    alert_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("alerts.id"), index=True)

    ix:        Mapped[int | None]    = mapped_column(Integer, nullable=True)
    start_ms:  Mapped[int | None]    = mapped_column(Integer, nullable=True)
    dur_ms:    Mapped[int | None]    = mapped_column(Integer, nullable=True)
    label:     Mapped[str]           = mapped_column(String(32), nullable=False)
    confidence:Mapped[float]         = mapped_column(Float, nullable=False)
    urgent:    Mapped[bool]          = mapped_column(Boolean, nullable=False, server_default="false")
    model_version: Mapped[str]       = mapped_column(String(32), nullable=False, default="h5-v1")

    created_at: Mapped[datetime]     = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
