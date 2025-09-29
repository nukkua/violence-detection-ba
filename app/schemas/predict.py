# app/schemas/predict.py
from typing import Literal
from pydantic import BaseModel, UUID4, Field

class ServerAgg(BaseModel):
    n: int
    max: float = Field(ge=0.0, le=1.0)
    mean: float = Field(ge=0.0, le=1.0)
    decision: Literal["pending", "confirmed", "dismissed"]

class PredictOut(BaseModel):
    label: Literal["violence", "non_violence"]
    confidence: float = Field(ge=0.0, le=1.0)
    alert_id: UUID4
    sent: bool
    urgent: bool
    model_version: str
    server_agg: ServerAgg
