from uuid import UUID, uuid4
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import select, func
from app.db import get_db
from app.models.alert import AlertORM
from app.schemas.alert import AlertCreate, Alert, AlertList

from app.services.telegram import TelegramService, TelegramError

router = APIRouter()

def to_schema(a: AlertORM) -> Alert:
    return Alert(
        id=a.id,
        user_id=a.user_id,
        message=a.message,
        confidence=a.confidence,
        lat=a.lat,
        lon=a.lon,
        sent=a.sent,
        telegram_message_id=a.telegram_message_id,
        created_at=a.created_at,
        updated_at=a.updated_at,
    )

@router.post("", response_model=Alert, status_code=status.HTTP_201_CREATED, summary="Create an alert")
def create_alert(payload: AlertCreate, db: Session = Depends(get_db)):
    obj = AlertORM(
        id=uuid4(),
        user_id=payload.user_id,
        message=payload.message,
        confidence=payload.confidence,
        lat=payload.lat,
        lon=payload.lon,
    )
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return to_schema(obj)

@router.get("", response_model=AlertList, summary="List alerts")
def list_alerts(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    total = db.scalar(select(func.count(AlertORM.id))) or 0
    rows = db.execute(
        select(AlertORM).order_by(AlertORM.created_at.desc()).limit(limit).offset(offset)
    ).scalars().all()
    return {"total": total, "items": [to_schema(r) for r in rows]}

@router.get("/{alert_id}", response_model=Alert, summary="Get an alert by ID")
def get_alert(alert_id: UUID, db: Session = Depends(get_db)):
    obj = db.get(AlertORM, alert_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")
    return to_schema(obj)

# Send an alert through Telegram

@router.post("/{alert_id}/send", response_model=Alert, summary="Send an alert through Telegram")
def send_alert(alert_id: UUID, db: Session = Depends(get_db)):
    obj = db.get(AlertORM, alert_id)
    if not obj:
        raise HTTPException(status_code=404, detail="Alerta no encontrada")

    # Build the message text
    parts = [f"[ALERTA] {obj.created_at.isoformat()}"]
    if obj.lat is not None and obj.lon is not None:
        parts.append(f"Ubicación: https://maps.google.com/?q={obj.lat},{obj.lon}")
    parts.append(f"Mensaje: {obj.message}")
    if obj.confidence is not None:
        parts.append(f"Conf: {obj.confidence:.2f}")
    text = "\n".join(parts)

    try:
        svc = TelegramService()
        if obj.lat is not None and obj.lon is not None:
            msg_id = svc.send_location_then_text(obj.lat, obj.lon, text)
        else:
            msg_id = svc.send_text(text)
    except TelegramError as e:
        # Return 502 for a Telegram error
        raise HTTPException(status_code=502, detail=f"Telegram: {e}")

    obj.sent = True
    obj.telegram_message_id = msg_id
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return to_schema(obj)



@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an alert")
def delete_alert(alert_id: UUID, db: Session = Depends(get_db)):
    obj = db.get(AlertORM, alert_id)
    if not obj:
        return  # idempotent
    db.delete(obj)
    db.commit()
    return
