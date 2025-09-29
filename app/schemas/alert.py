from typing import Annotated, Optional
from pydantic import BaseModel, StringConstraints, UUID4, Field
from datetime import datetime

ShortText = Annotated[str, StringConstraints(min_length=1, max_length=280, strip_whitespace=True)]

class AlertCreate(BaseModel):
    user_id: Optional[UUID4] = None
    message: ShortText
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)

class Alert(BaseModel):
    id: UUID4
    user_id: Optional[UUID4] = None
    message: str
    confidence: Optional[float] = None
    lat: Optional[float] = None
    lon: Optional[float] = None
    sent: bool
    telegram_message_id: Optional[str] = None
    created_at: datetime
    updated_at: datetime

class AlertList(BaseModel):
    total: int
    items: list[Alert]
