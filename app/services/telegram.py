import os, httpx
from typing import Optional

class TelegramError(Exception):
    pass

class TelegramService:
    def __init__(self, token: Optional[str] = None, chat_id: Optional[str] = None):
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID", "")
        if not self.token or not self.chat_id:
            raise TelegramError("TELEGRAM_BOT_TOKEN o TELEGRAM_CHAT_ID no configurados")
        self.base = f"https://api.telegram.org/bot{self.token}"

    def _url(self, method: str) -> str:
        return f"{self.base}/{method}"

    def send_text(self, text: str) -> str:
        """Devuelve message_id si ok, lanza TelegramError si falla."""
        payload = {"chat_id": self.chat_id, "text": text, "disable_web_page_preview": True}
        with httpx.Client(timeout=10.0) as client:
            r = client.post(self._url("sendMessage"), json=payload)
            if r.status_code != 200:
                raise TelegramError(f"HTTP {r.status_code}: {r.text}")
            data = r.json()
            if not data.get("ok"):
                raise TelegramError(f"API error: {data}")
            return str(data["result"]["message_id"])

    def send_location_then_text(self, lat: float, lon: float, text: str) -> str:
        """Opcional: primero location, luego texto. Devuelve message_id del texto."""
        with httpx.Client(timeout=10.0) as client:
            r1 = client.post(self._url("sendLocation"), json={"chat_id": self.chat_id, "latitude": lat, "longitude": lon})
            if r1.status_code != 200 or not r1.json().get("ok"):
                # fallback: solo texto con link
                pass
            r2 = client.post(self._url("sendMessage"), json={"chat_id": self.chat_id, "text": text, "disable_web_page_preview": True})
            if r2.status_code != 200:
                raise TelegramError(f"HTTP {r2.status_code}: {r2.text}")
            data = r2.json()
            if not data.get("ok"):
                raise TelegramError(f"API error: {data}")
            return str(data["result"]["message_id"])


def send_alert_to_telegram(alert) -> str:
    """
    Recibe un objeto AlertORM (con .message, .lat, .lon) y envía la notificación.
    Devuelve el message_id del texto enviado. Lanza TelegramError si falla.
    """
    svc = TelegramService()
    text = str(alert.message)

    # Si hay coords → primero ubicación y luego texto (usa tu método ya hecho)
    if alert.lat is not None and alert.lon is not None:
        return svc.send_location_then_text(float(alert.lat), float(alert.lon), text)

    # Sin coords → solo texto
    return svc.send_text(text)
