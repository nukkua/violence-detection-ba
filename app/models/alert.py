import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, Float, Boolean, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.db import Base

class AlertORM(Base):
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    # Relación opcional al usuario (no forzamos FK por simplicidad del MVP)
    user_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    message: Mapped[str] = mapped_column(String(280), nullable=False)          # texto corto
    confidence: Mapped[float] = mapped_column(Float, nullable=True)            # prob. del modelo (0..1)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lon: Mapped[float | None] = mapped_column(Float, nullable=True)

    sent: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default="false")
    telegram_message_id: Mapped[str | None] = mapped_column(String(64), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
