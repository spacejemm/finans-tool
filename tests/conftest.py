"""Testler gerçek finans.db'ye dokunmasın: app import edilmeden önce geçici bir SQLite'a yönlendir
(load_dotenv var olan ortam değişkenini ezmez)."""
import os
import tempfile

_tmp = tempfile.mkdtemp(prefix="finanstool-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ.setdefault("SESSION_SECRET", "test-secret")
os.environ["DISABLE_BACKGROUND"] = "1"
