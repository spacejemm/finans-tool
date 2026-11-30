"""İlk yükleme: private/portfolio.md'deki pozisyonları ve verilen takip listesini veritabanına yazar.
Sonraki düzenlemeler web panelinden yapılır. Tekrar çalıştırmak güvenlidir (üzerine yazar, silmez).

Kullanım:  python -m scripts.import_portfolio [SEMBOL ...]   (argümanlar takip listesine eklenir)
"""
import sys

from app.db import SessionLocal, init_db
from app.portfolio import add_watch, normalize_symbol, parse_portfolio_md, upsert_holding


def main(watch_args: list[str]) -> None:
    init_db()
    with SessionLocal() as s:
        pos = parse_portfolio_md()
        for p in pos:
            upsert_holding(s, p.symbol, p.shares, p.avg_cost, p.sub_portfolio)
        s.flush()
        added, skipped, bad = [], [], []
        for raw in " ".join(watch_args).replace(",", " ").split():
            sym = normalize_symbol(raw)
            if not sym:
                bad.append(raw)
            elif add_watch(s, sym):
                added.append(sym)
            else:
                skipped.append(sym)
        s.commit()
    print(f"Portföy: {len(pos)} pozisyon yazıldı.")
    print(f"Takip listesine eklendi: {len(added)}" + (f" · zaten var/portföyde: {', '.join(skipped)}" if skipped else ""))
    if bad:
        print(f"Geçersiz sembol: {bad}")


if __name__ == "__main__":
    main(sys.argv[1:])
