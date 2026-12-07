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
        """Return the message ID on success or raise TelegramError on failure."""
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
        """Send the location, then the text, and return the text message ID."""
        with httpx.Client(timeout=10.0) as client:
            r1 = client.post(self._url("sendLocation"), json={"chat_id": self.chat_id, "latitude": lat, "longitude": lon})
            if r1.status_code != 200 or not r1.json().get("ok"):
                # Fall back to sending the text only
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
    Send a notification for an AlertORM with message, lat, and lon fields.
    Return the text message ID on success or raise TelegramError on failure.
    """
    svc = TelegramService()
    text = str(alert.message)

    # With coordinates, send the location before the text
    if alert.lat is not None and alert.lon is not None:
        return svc.send_location_then_text(float(alert.lat), float(alert.lon), text)

    # Without coordinates, send only the text
    return svc.send_text(text)
