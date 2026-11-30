"""Panel şifresini ayarlar: şifreyi sorar, özetini .env'deki PANEL_PASSWORD_HASH satırına yazar.
Şifrenin kendisi hiçbir yere kaydedilmez. Kendi terminalinde çalıştır:  .venv\\Scripts\\python scripts\\set_password.py
"""
import getpass
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from app.auth import hash_password  # noqa: E402

env = Path(__file__).resolve().parent.parent / ".env"
pw = getpass.getpass("Yeni panel şifresi: ")
if len(pw) < 10:
    sys.exit("En az 10 karakter olmalı.")
if getpass.getpass("Tekrar: ") != pw:
    sys.exit("Şifreler eşleşmedi.")
line = f"PANEL_PASSWORD_HASH={hash_password(pw)}"
text = env.read_text(encoding="utf-8") if env.exists() else ""
text = re.sub(r"^PANEL_PASSWORD_HASH=.*$", line, text, flags=re.M) if "PANEL_PASSWORD_HASH=" in text else text + f"\n{line}\n"
env.write_text(text, encoding="utf-8")
print("Şifre ayarlandı. Paneli yeniden başlat.")
