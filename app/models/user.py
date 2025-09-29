import uuid
from datetime import date, datetime

from sqlalchemy import String, Date, DateTime, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

class UserORM(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    nombre: Mapped[str] = mapped_column(String(200), nullable=False)
    nacido_el: Mapped[date] = mapped_column(Date, nullable=False)          
    nacido_en: Mapped[str] = mapped_column(String(200), nullable=False)
    estado_civil: Mapped[str] = mapped_column(String(100), nullable=False)
    profesion: Mapped[str] = mapped_column(String(200), nullable=False)
    domicilio: Mapped[str] = mapped_column(String(250), nullable=False)

    ci: Mapped[str] = mapped_column(                                       
        String(20), nullable=False, unique=True, index=True
    )
    genero: Mapped[str]  = mapped_column(
        String(20), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(                          
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
