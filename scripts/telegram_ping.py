"""Telegram'a tek bir test mesajı gönderir. Sadece elle çalıştırılır: python scripts/telegram_ping.py"""
import os
import httpx
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    r = httpx.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                   json={"chat_id": chat, "text": "finanstool test mesajı: bot çalışıyor ✅"}, timeout=20)
    print(r.status_code, r.json().get("ok"), r.json().get("description", ""))


if __name__ == "__main__":
    main()
