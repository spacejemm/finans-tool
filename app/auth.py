"""Tek kullanıcılı panel şifresi: scrypt özeti + basit deneme sınırı."""
import base64
import hashlib
import hmac
import os
import time
from collections import defaultdict, deque

N, R, P = 2**14, 8, 1
MAX_FAILS, WINDOW_SEC = 5, 15 * 60
_fails: dict[str, deque] = defaultdict(deque)


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P)
    return "scrypt$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(digest).decode()


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, salt_b64, digest_b64 = stored.split("$")
    except ValueError:
        return False
    if algo != "scrypt":
        return False
    digest = hashlib.scrypt(password.encode(), salt=base64.b64decode(salt_b64), n=N, r=R, p=P)
    return hmac.compare_digest(digest, base64.b64decode(digest_b64))


def too_many_attempts(client_id: str, now: float | None = None) -> bool:
    now = now or time.time()
    q = _fails[client_id]
    while q and now - q[0] > WINDOW_SEC:
        q.popleft()
    return len(q) >= MAX_FAILS


def record_failure(client_id: str, now: float | None = None) -> None:
    _fails[client_id].append(now or time.time())
