from pydantic import BaseModel, condecimal, constr
from typing import Optional, Dict

class NotifyRequest(BaseModel):
    lat: condecimal(ge=-90, le=90)
    lon: condecimal(ge=-180, le=180)
    message: constr(min_length=1, max_length=500)
    meta: Optional[Dict] = None

class NotifyResponse(BaseModel):
    ok: bool
    delivered: bool
    telegram_message_id: Optional[int] = None
    sent_at: str
