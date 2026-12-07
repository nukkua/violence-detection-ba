from fastapi import APIRouter
from datetime import datetime, timezone
from app.schemas.notify import NotifyRequest, NotifyResponse

router = APIRouter()

@router.post("", response_model=NotifyResponse, summary="Notify Telegram (stub)")
async def notify(payload: NotifyRequest):
    return NotifyResponse(
        ok=True,
        delivered=False,  # This endpoint does not send notifications
        telegram_message_id=None,
        sent_at=datetime.now(timezone.utc).isoformat()
    )
