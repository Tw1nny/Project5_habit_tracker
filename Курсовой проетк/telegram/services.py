import requests
from django.conf import settings


def send_telegram_message(chat_id, text):
    """Send a message through Telegram Bot API."""
    if not settings.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не настроен.")

    url = (
        f"{settings.TELEGRAM_API_URL.rstrip('/')}/"
        f"bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    )
    response = requests.post(
        url,
        json={"chat_id": chat_id, "text": text},
        timeout=10,
    )
    response.raise_for_status()
    return response.json()
