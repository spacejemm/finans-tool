import sys

# Windows konsolu (cp1254) emoji/Türkçe basarken çökmesin
for _s in (sys.stdout, sys.stderr):
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
