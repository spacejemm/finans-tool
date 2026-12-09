"""Telegram'a tek yönlü mesaj gönderimi (bot komut almaz)."""
import html
import os
import time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import httpx

QUIET_HOURS = range(0, 8)  # TSİ 00:00-07:59: her mesaj sessiz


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


def _call(method: str, payload: dict) -> dict:
    """Bot API çağrısı; geçici ağ kopmalarında 3 deneme (Actions'ta görüldü: Connection reset by peer)."""
    tok = os.environ["TELEGRAM_BOT_TOKEN"]
    for attempt in range(3):
        try:
            r = httpx.post(f"https://api.telegram.org/bot{tok}/{method}", json=payload, timeout=20)
            break
        except httpx.TransportError:
            if attempt == 2:
                raise
            time.sleep(2 * 2 ** attempt)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram hatası: {data.get('description')}")
    return data["result"]


def silent(loud: bool, now_utc: datetime | None = None) -> bool:
    """Bildirim sessiz mi gitsin? Sadece önemli (loud) mesajlar ses çıkarır, gece saatlerinde hiçbiri."""
    hour = (now_utc or datetime.now(timezone.utc)).astimezone(ZoneInfo("Europe/Istanbul")).hour
    return not loud or hour in QUIET_HOURS


def send_message(text: str, buttons: list[list[tuple[str, str]]] | None = None, loud: bool = False) -> int:
    """HTML biçimli mesaj gönderir, mesaj kimliğini döner; hata olursa istisna fırlatır.
    buttons: satır satır (yazı, callback_data) çiftleri; mesajın altında buton olarak çıkar.
    loud: önemli mesaj (sesli bildirim); varsayılan sessiz. Gece (QUIET_HOURS) her zaman sessiz."""
    return _call("sendMessage", {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "text": text, "parse_mode": "HTML",
                                 "disable_web_page_preview": True, "disable_notification": silent(loud),
                                 **_markup(buttons)})["message_id"]


def _markup(buttons: list[list[tuple[str, str]]] | None) -> dict:
    if buttons is None:
        return {}
    return {"reply_markup": {"inline_keyboard": [[{"text": t, "callback_data": d} for t, d in row] for row in buttons]}}


def edit_message(message_id: int, text: str, buttons: list[list[tuple[str, str]]] | None = None) -> None:
    """Gönderilmiş mesajın metnini (ve butonlarını) değiştirir. buttons=[] butonları kaldırır."""
    try:
        _call("editMessageText", {"chat_id": os.environ["TELEGRAM_CHAT_ID"], "message_id": message_id, "text": text,
                                  "parse_mode": "HTML", "disable_web_page_preview": True, **_markup(buttons)})
    except RuntimeError as e:
        if "not modified" not in str(e):  # aynı metin tekrar gönderildiyse sorun değil
            raise


def get_updates(offset: int) -> list[dict]:
    """Bota gelen olaylar (buton tıklamaları). Telegram 24 saat saklar; offset işlenenleri onaylar."""
    return _call("getUpdates", {"offset": offset, "timeout": 0, "allowed_updates": ["callback_query"]})


def answer_callback(callback_id: str, text: str) -> None:
    """Tıklamaya kısa yanıt (Telegram'da üstte beliren bildirim). Eski tıklamalarda hata verir, yok sayılır."""
    try:
        _call("answerCallbackQuery", {"callback_query_id": callback_id, "text": text})
    except (RuntimeError, httpx.HTTPError):
        pass
