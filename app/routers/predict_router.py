from __future__ import annotations
import os
import logging
from statistics import mean
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, UploadFile, HTTPException, Depends, Form, status
from sqlalchemy.orm import Session
from sqlalchemy import select

from app.db import get_db
from app.models.alert import AlertORM
from app.models.alert_windows import AlertWindowORM
from app.schemas.predict import PredictOut, ServerAgg
from app.services.telegram import TelegramService, TelegramError
from app.ml.model import load_model, predict_from_wav_bytes

router = APIRouter()

log = logging.getLogger("uvicorn.error")  # This logger appears in Docker logs

TAU_HI = float(os.getenv("PREDICT_TAU_HI", "0.85"))   # Urgent window: notify immediately
TAU_LO = float(os.getenv("PREDICT_TAU_LO", "0.35"))   # Low confidence: possible false alarm at the end
MODEL_VERSION = os.getenv("MODEL_VERSION", "h5-v1")

log.info("[predict] init: TAU_HI=%.2f TAU_LO=%.2f MODEL=%s", TAU_HI, TAU_LO, MODEL_VERSION)
log.info("[predict] TELEGRAM_BOT_TOKEN set=%s CHAT_ID set=%s",
         bool(os.getenv("TELEGRAM_BOT_TOKEN")), bool(os.getenv("TELEGRAM_CHAT_ID")))

def _loc_line(alert: AlertORM) -> str:
    if alert.lat is not None and alert.lon is not None:
        return f"📍 https://maps.google.com/?q={alert.lat},{alert.lon}"
    return "📍 Ubicación no disponible"

def _send_new_telegram(alert: AlertORM, text: str) -> Optional[str]:
    """
    Always send a new message.
    With coordinates, send the location followed by text; otherwise send only text.
    Return the text message ID on success, or None on TelegramError.
    """
    try:
        svc = TelegramService()
        log.info("[predict] Telegram: enviando → chat_id=%s lat=%s lon=%s",
                 getattr(svc, "chat_id", "?"), alert.lat, alert.lon)
        if alert.lat is not None and alert.lon is not None:
            msg_id = svc.send_location_then_text(float(alert.lat), float(alert.lon), text)
            log.info("[predict] Telegram OK (location+text) → msg_id=%s", msg_id)
            return msg_id
        else:
            msg_id = svc.send_text(text)
            log.info("[predict] Telegram OK (text) → msg_id=%s", msg_id)
            return msg_id
    except TelegramError as e:
        log.error("[predict] Telegram ERROR: %s", e)
        return None


def _msg_urgent_now(
    alert: AlertORM, conf: float, agg_n: int, agg_max: float, agg_mean: float,
    window_ix: Optional[int], start_ms: Optional[int], dur_ms: Optional[int]
) -> str:
    rng = f" ({start_ms}–{(start_ms or 0)+(dur_ms or 0)} ms)" if start_ms is not None and dur_ms is not None else ""
    return "\n".join([
        "🚨 ALERTA URGENTE: posible violencia intrafamiliar",
        f"🔴 Confianza (ventana actual): {conf:.2f} (umbral {TAU_HI:.2f})",
        f"🪪 ID alerta: {alert.id}",
        f"👤 Usuario: {alert.user_id or '—'}",
        _loc_line(alert),
        f"🤖 Modelo: {MODEL_VERSION}",
        f"📈 Ventanas procesadas: {agg_n} | max={agg_max:.2f} | mean={agg_mean:.2f}",
        f"🎙️ Ventana #{window_ix if window_ix is not None else '—'}{rng}",
        "⚠️ Acción inmediata recomendada.",
    ])

def _msg_final_confirmed(alert: AlertORM, agg_n: int, agg_max: float, agg_mean: float) -> str:
    return "\n".join([
        "🚨 RESULTADO FINAL: alta probabilidad de violencia intrafamiliar",
        f"🪪 ID alerta: {alert.id}",
        f"👤 Usuario: {alert.user_id or '—'}",
        _loc_line(alert),
        f"🤖 Modelo: {MODEL_VERSION}",
        f"📈 Ventanas: {agg_n} | max={agg_max:.2f} | mean={agg_mean:.2f}",
        "⚠️ Se confirma el caso; se recomienda atención inmediata.",
    ])

def _msg_final_dismissed(alert: AlertORM, agg_n: int, agg_max: float, agg_mean: float) -> str:
    return "\n".join([
        "ℹ️ RESULTADO FINAL: baja probabilidad de violencia",
        f"🪪 ID alerta: {alert.id}",
        f"👤 Usuario: {alert.user_id or '—'}",
        _loc_line(alert),
        f"🤖 Modelo: {MODEL_VERSION}",
        f"📈 Ventanas: {agg_n} | max={agg_max:.2f} | mean={agg_mean:.2f}",
        "🔎 Probable falsa alarma; se sugiere verificación preventiva en terreno.",
    ])

def _msg_final_pending(alert: AlertORM, agg_n: int, agg_max: float, agg_mean: float) -> str:
    return "\n".join([
        "🟡 RESULTADO FINAL: ambiguo / evidencia insuficiente",
        f"🪪 ID alerta: {alert.id}",
        f"👤 Usuario: {alert.user_id or '—'}",
        _loc_line(alert),
        f"🤖 Modelo: {MODEL_VERSION}",
        f"📈 Ventanas: {agg_n} | max={agg_max:.2f} | mean={agg_mean:.2f}",
        "🔎 No se puede descartar. Recomendamos verificación en terreno.",
    ])

@router.post("", response_model=PredictOut, status_code=status.HTTP_200_OK,
             summary="Classify an audio clip and try to notify Telegram if urgent, or at the end if no urgent notice was sent")
def predict(
    audio: UploadFile,
    alert_id: UUID = Form(...),              # ID of the alert created by the client
    window_ix: Optional[int] = Form(None),
    start_ms: Optional[int] = Form(None),
    dur_ms: Optional[int] = Form(None),
    final: bool = Form(False),
    db: Session = Depends(get_db),
):
    # 1) Validate the alert
    alert = db.get(AlertORM, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="alert_id no existe")

    # 2) Run inference
    raw = audio.file.read()
    load_model()
    try:
        conf = float(predict_from_wav_bytes(raw))
    except Exception as e:
        raise HTTPException(status_code=415, detail=f"No pude procesar el audio: {e}")

    # Apply an offset to the current confidence score for decisions
    adjusted_conf = min(1.0, conf + 0.05)
    label = "violence" if adjusted_conf >= 0.5 else "non_violence"
    urgent = adjusted_conf >= TAU_HI

    # 3) Store the window
    win = AlertWindowORM(
        alert_id=alert.id,
        ix=window_ix,
        start_ms=start_ms,
        dur_ms=dur_ms,
        label=label,
        confidence=adjusted_conf,  # Store the adjusted confidence score
        urgent=urgent,
        model_version=MODEL_VERSION,
    )
    db.add(win)
    db.commit()

    # 4) Compute session-wide statistics
    rows = db.execute(
        select(AlertWindowORM.confidence, AlertWindowORM.label)
        .where(AlertWindowORM.alert_id == alert.id)
        .order_by(AlertWindowORM.created_at.asc())
    ).all()
    confs = [float(r[0]) for r in rows]
    labels = [str(r[1]) for r in rows]

    # Apply a +0.05 offset to compensate for underdetection by the model
    adjusted_confs = [min(1.0, c + 0.05) for c in confs]
    
    agg_n = len(confs)
    agg_max = max(adjusted_confs) if adjusted_confs else 0.0
    
    # Average the adjusted scores across all windows
    agg_mean = float(mean(adjusted_confs)) if adjusted_confs else 0.0
    
    # has_hi uses adjusted confidence scores
    has_hi = any(lbl == "violence" and c >= TAU_HI for c, lbl in zip(adjusted_confs, labels))

    log.info("[predict] alert_id=%s urgent=%s final=%s conf=%.3f agg(n=%d max=%.3f mean=%.3f has_hi=%s)",
             alert.id, urgent, final, conf, agg_n, agg_max, agg_mean, has_hi)

    # 5) Notify immediately only for an urgent window with no prior urgent notice
    if urgent:
        # Check whether an urgent notice has already been sent
        urgent_already_sent = (alert.sent and alert.message and "urgente" in alert.message.lower())
        
        if not urgent_already_sent:
            text = _msg_urgent_now(
                alert=alert, conf=conf, agg_n=agg_n, agg_max=max(agg_max, conf), agg_mean=agg_mean,
                window_ix=window_ix, start_ms=start_ms, dur_ms=dur_ms
            )
            msg_id = _send_new_telegram(alert, text)
            if msg_id:
                log.info("[predict] URGENTE enviado → msg_id=%s", msg_id)
                alert.sent = True
                alert.telegram_message_id = msg_id
                alert.message = "Confirmada por ML (ventana urgente)"
                alert.confidence = max(agg_max, conf)
                db.add(alert); db.commit(); db.refresh(alert)
            else:
                log.warning("[predict] URGENTE NO enviado (se reintentará al final si llega final=true)")

    # 6) Notify at the end only if this is the final window and no urgent notice was sent
    if final:
        # Skip the final notice if an urgent notice has already been sent
        urgent_was_sent = (alert.sent and alert.message and "urgente" in alert.message.lower())
        
        if not urgent_was_sent:
            if agg_max < 0.5 and agg_mean <= TAU_LO:
                text = _msg_final_dismissed(alert, agg_n, agg_max, agg_mean)
                alert.message = "Descartada por ML (baja probabilidad)"
            elif agg_mean >= 0.8 or has_hi:
                text = _msg_final_confirmed(alert, agg_n, agg_max, agg_mean)
                alert.message = "Confirmada por ML"
            else:
                text = _msg_final_pending(alert, agg_n, agg_max, agg_mean)
                alert.message = "En verificación (requiere revisión)"

            msg_id = _send_new_telegram(alert, text)
            if msg_id:
                log.info("[predict] FINAL enviado → msg_id=%s", msg_id)
                alert.sent = True
                alert.telegram_message_id = msg_id
                alert.confidence = agg_max
                db.add(alert); db.commit(); db.refresh(alert)
            else:
                log.error("[predict] FINAL NO enviado (quedó sent=False; reintenta manualmente)")

    # 7) Compute the decision reported in the response
    decision = (
        "confirmed" if has_hi else
        ("dismissed" if (final and agg_max < 0.5 and agg_mean <= TAU_LO) else
         ("confirmed" if (final and agg_mean >= 0.8) else "pending"))
    )

    return PredictOut(
        label=label,
        confidence=adjusted_conf,  # Return the adjusted confidence score
        alert_id=alert.id,
        sent=bool(alert.sent),
        urgent=urgent,
        model_version=MODEL_VERSION,
        server_agg=ServerAgg(
            n=agg_n,
            max=agg_max,
            mean=agg_mean,
            decision=decision,
        ),
    )
