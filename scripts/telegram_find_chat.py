"""Bota yazılmış mesajlardan sohbet kimliğini bulur (önce bota /start yazılmalı)."""
import os
import httpx
from dotenv import load_dotenv

load_dotenv()
tok = os.environ["TELEGRAM_BOT_TOKEN"]
r = httpx.get(f"https://api.telegram.org/bot{tok}/getUpdates", timeout=20).json()
chats = {(u["message"]["chat"]["id"], u["message"]["chat"].get("type"))
         for u in r.get("result", []) if "message" in u}
print("ok:", r.get("ok"), "| bulunan sohbetler:", chats or "yok")
