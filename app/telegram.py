"""Telegram'a tek yönlü mesaj gönderimi (bot komut almaz)."""
import html
import os
import httpx


def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def send_message(text: str) -> None:
    """HTML biçimli mesaj gönderir; hata olursa istisna fırlatır."""
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    r = httpx.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                   json={"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
                   timeout=20)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram hatası: {data.get('description')}")
