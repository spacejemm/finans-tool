"""Telegram'a tek yönlü mesaj gönderimi (bot komut almaz)."""
import html
import os
import time
import httpx


def esc(text: str) -> str:
    return html.escape(str(text), quote=False)


def sections(items: list, symbol_of, render, watch: frozenset[str]) -> list[str]:
    """Mesaj satırlarını 'Portföy' ve 'Takip listesi' başlıkları altında gruplar (sıra korunur; boş grup yazılmaz).
    render(item) -> o öğenin satırları."""
    out: list[str] = []
    for title, group in (("Portföy", [i for i in items if symbol_of(i) not in watch]),
                         ("Takip listesi", [i for i in items if symbol_of(i) in watch])):
        if group:
            if out:
                out.append("")
            out.append(f"<b>{title}</b>")
            for i in group:
                out += render(i)
    return out


def send_message(text: str) -> None:
    """HTML biçimli mesaj gönderir; hata olursa istisna fırlatır."""
    tok, chat = os.environ["TELEGRAM_BOT_TOKEN"], os.environ["TELEGRAM_CHAT_ID"]
    for attempt in range(3):  # geçici ağ kopmalarına karşı (Actions'ta görüldü: Connection reset by peer)
        try:
            r = httpx.post(f"https://api.telegram.org/bot{tok}/sendMessage",
                           json={"chat_id": chat, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True},
                           timeout=20)
            break
        except httpx.TransportError:
            if attempt == 2:
                raise
            time.sleep(2 * 2 ** attempt)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram hatası: {data.get('description')}")
