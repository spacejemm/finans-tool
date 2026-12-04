import sys

# Windows konsolu (cp1254) emoji/Türkçe basarken çökmesin
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")

# Public repoda Actions logları herkese açık: orada sembol adı, mesaj içeriği ve hata ayrıntısı (URL'de sembol olur)
# yazılmaz, sadece sayılar. Yerelde her şey olduğu gibi basılır.
import os

PUBLIC_LOG = os.environ.get("GITHUB_ACTIONS") == "true"


def sym(s: str) -> str:
    return "<sembol>" if PUBLIC_LOG else s


def syms(lst: list[str]) -> str:
    return f"{len(lst)} sembol" if PUBLIC_LOG else str(lst)


def body(msg: str) -> str:
    return f"(mesaj içeriği public logda gizli, {msg.count(chr(10)) + 1} satır)" if PUBLIC_LOG else msg


def err(e: Exception) -> str:
    if not PUBLIC_LOG:
        return str(e)
    status = getattr(getattr(e, "response", None), "status_code", None)
    return type(e).__name__ + (f" {status}" if status else "")
