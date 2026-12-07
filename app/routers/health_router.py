from fastapi import APIRouter
from datetime import datetime, timezone
from app.config import Config
from app.db import ping_db

router = APIRouter()

@router.get("", summary="Health (stub)")
def health():
    return {
        "status": "ok",
        "utc": datetime.now(timezone.utc).isoformat(),
        "env": Config.ENV,
        "db_ok": ping_db(),         # Ping PostgreSQL
        "model_loaded": False,      # Does not check whether the model is loaded
        "model_version": Config.MODEL_VERSION
    }
