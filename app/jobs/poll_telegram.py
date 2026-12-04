"""Telegram buton tıklamalarını işler (15 dakikada bir). Sadece kendi sohbetimizden gelen, tanınan butonlar işlenir:
haftalık öneriyi takip listesine ekle ya da geç. Bot yazılı komut almaz.

Kullanım:  python -m app.jobs.poll_telegram
"""
import os

from sqlalchemy import select

from app.db import BotState, SessionLocal, Suggestion, init_db
from app.peers_scan import format_weekly, parse_callback
from app.portfolio import add_watch, load_positions
from app.telegram import answer_callback, edit_message, get_updates

OFFSET_KEY = "tg_offset"


def run() -> None:
    init_db()
    chat = os.environ["TELEGRAM_CHAT_ID"]
    with SessionLocal() as s:
        state = s.get(BotState, OFFSET_KEY) or BotState(key=OFFSET_KEY, value="0")
        updates = get_updates(int(state.value or 0))
        handled, touched = 0, set()
        for u in updates:
            state.value = str(u["update_id"] + 1)
            cq = u.get("callback_query")
            if not cq or str(cq.get("message", {}).get("chat", {}).get("id")) != chat:
                continue  # başka sohbetten gelen ya da buton olmayan olay
            parsed = parse_callback(cq.get("data", ""))
            sg = s.get(Suggestion, parsed[0]) if parsed else None
            if not sg:
                answer_callback(cq["id"], "Bu buton artık geçerli değil.")
                continue
            if sg.status == "pending":
                sg.status = parsed[1]
                if sg.status == "added":
                    add_watch(s, sg.symbol, note=f"bağlantılı: {sg.related.replace(',', ', ')} rakibi")
                handled += 1
                touched.add((sg.week, sg.message_id))
            answer_callback(cq["id"], f"{sg.symbol}: {'takibe eklendi' if sg.status == 'added' else 'geçildi'}")
        s.merge(state)
        s.commit()  # önce kaydet, sonra mesajı güncelle (tekrar işlenirse durum zaten pending değil)
        held = {p.symbol for p in load_positions()}
        for week, mid in touched:
            if not mid:
                continue
            sugs = list(s.scalars(select(Suggestion).where(Suggestion.message_id == mid).order_by(Suggestion.id)))
            text, buttons = format_weekly(sugs, held, week)
            edit_message(mid, text, buttons)
    print(f"{len(updates)} olay, {handled} öneri işlendi.")


if __name__ == "__main__":
    run()
