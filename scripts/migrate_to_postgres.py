"""Yerel SQLite verisini DATABASE_URL'deki Postgres'e (Neon) kopyalar.

Kullanım:  python -m scripts.migrate_to_postgres [--source finans.db] [--replace]

Hedefte tablolar yoksa oluşturulur. Hedef tablo boş değilse durur; --replace verilirse
hedefteki tüm satırları silip baştan kopyalar. Kaynak (SQLite) dosyasına dokunulmaz.
"""
import argparse
import sys

from sqlalchemy import create_engine, func, select

from app.db import DATABASE_URL, Base, engine as target


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="finans.db")
    ap.add_argument("--replace", action="store_true")
    args = ap.parse_args()

    if not DATABASE_URL.startswith("postgresql"):
        sys.exit("DATABASE_URL Postgres değil (.env'ye Neon adresini koy).")
    source = create_engine(f"sqlite:///{args.source}")
    Base.metadata.create_all(target)

    tables = Base.metadata.sorted_tables
    with source.connect() as src, target.begin() as dst:
        nonempty = [t.name for t in tables if dst.execute(select(func.count()).select_from(t)).scalar()]
        if nonempty and not args.replace:
            sys.exit(f"Hedefte veri var: {', '.join(nonempty)}. Üzerine yazmak için --replace.")
        for t in reversed(tables):
            dst.execute(t.delete())
        for t in tables:
            rows = [dict(r._mapping) for r in src.execute(select(t))]
            for i in range(0, len(rows), 5000):
                dst.execute(t.insert(), rows[i:i + 5000])
            print(f"{t.name}: {len(rows)} satır")
        # SERIAL id'li tablolarda sayaç kopyalanan en büyük id'nin ardından devam etsin
        for t in tables:
            if [c.name for c in t.primary_key.columns] == ["id"]:
                dst.exec_driver_sql(
                    f"SELECT setval(pg_get_serial_sequence('{t.name}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {t.name}), 0) + 1, false)")
    print("Tamam.")


if __name__ == "__main__":
    main()
