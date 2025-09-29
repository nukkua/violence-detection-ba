import os

class Config:
    ENV = os.getenv("ENV", "dev")
    APP_NAME = os.getenv("APP_NAME", "violence-mvp")
    MODEL_VERSION = os.getenv("MODEL_VERSION", "v0")
    TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
