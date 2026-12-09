"""cron-job.org'da GitHub workflow'larını tetikleyen işleri kurar (GitHub'ın kendi zamanlayıcısı güvenilmez).

Gereken (.env, repoya girmez):
  CRONJOB_API_KEY    cron-job.org → Settings → API
  GH_DISPATCH_TOKEN  GitHub fine-grained PAT: sadece finans-tool, Actions: Read and write

Kullanım:  python -m scripts.setup_cronjobs           (sadece planı yazdırır)
           python -m scripts.setup_cronjobs --apply   (eksik işleri oluşturur; aynı başlıklı iş varsa atlar)
Ayrıca paneli uyanık tutan bir GET işi (PING).
Saatler UTC (workflow'lardaki eski cron'larla aynı). wdays: 0=Pazar ... 6=Cumartesi.
Anahtarlar hiçbir zaman ekrana basılmaz.
"""
import json
import os
import sys
import time

import httpx
from dotenv import load_dotenv

REPO = "spacejemm/finans-tool"
API = "https://api.cron-job.org"
WEEKDAYS = [1, 2, 3, 4, 5]
TUE_SAT = [2, 3, 4, 5, 6]  # gecenin devamı UTC'de ertesi gün

# (başlık, workflow dosyası, inputs, saatler, dakikalar, haftanın günleri)
JOBS = [
    ("finans · DMA kontrolü", "dma.yml", None, list(range(13, 21)), [0, 15, 30, 45], WEEKDAYS),
    ("finans · Kapanış sonrası 1/4", "after-close.yml", {"final": "false", "fundamentals": "true"}, [23], [20], WEEKDAYS),
    ("finans · Kapanış sonrası 2-3/4", "after-close.yml", {"final": "false", "fundamentals": "false"}, [0, 1], [20], TUE_SAT),
    ("finans · Kapanış sonrası 4/4", "after-close.yml", {"final": "true", "fundamentals": "false"}, [2], [20], TUE_SAT),
    ("finans · Sabah işleri", "morning.yml", None, [6], [0], WEEKDAYS),
    ("finans · Bilanço sonuçları (bmo)", "results.yml", None, [9, 10], [30], WEEKDAYS),
    ("finans · Bilanço sonuçları (amc)", "results.yml", None, [19, 20], [0], WEEKDAYS),
    ("finans · Telegram butonları", "telegram-buttons.yml", None, [-1], [0, 15, 30, 45], [-1]),
    ("finans · Haftalık bağlantılı bilançolar", "weekly-peers.yml", None, [5], [30], [1]),
    ("finans · Makro haberler", "macro-news.yml", None, [1, 5, 9, 13, 17, 21], [40], [-1]),
    ("finans · Haftalık sektör raporu", "weekly-sectors.yml", None, [7, 9], [0], [6]),
]

# Render ücretsiz planı 15 dk istek gelmezse uyutur (ilk açılış ~30 sn). 10 dk'da bir /health isteği uyanık tutar.
# Sadece 07:00-01:59 TSİ (04-22 UTC): ayda ~590 saat, ücretsiz 750 saatlik sınırın altında; gece uyur.
PING = ("finans · Panel uyanık tut", "https://finans-tool.onrender.com/health", list(range(4, 23)), [0, 10, 20, 30, 40, 50])


def ping_body(title, url, hours, minutes):
    return {"job": {
        "title": title, "url": url, "enabled": True, "saveResponses": False, "requestMethod": 0,  # GET
        "schedule": {"timezone": "UTC", "expiresAt": 0, "hours": hours, "minutes": minutes,
                     "mdays": [-1], "months": [-1], "wdays": [-1]},
        "notification": {"onFailure": False, "onSuccess": False, "onDisable": True},
    }}


def job_body(title, workflow, inputs, hours, minutes, wdays, gh_token):
    payload = {"ref": "main"} | ({"inputs": inputs} if inputs else {})
    return {"job": {
        "title": title,
        "url": f"https://api.github.com/repos/{REPO}/actions/workflows/{workflow}/dispatches",
        "enabled": True,
        "saveResponses": True,
        "requestMethod": 1,  # POST
        "schedule": {"timezone": "UTC", "expiresAt": 0, "hours": hours, "minutes": minutes,
                     "mdays": [-1], "months": [-1], "wdays": wdays},
        "extendedData": {
            "headers": {"Authorization": f"Bearer {gh_token}", "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28", "Content-Type": "application/json"},
            "body": json.dumps(payload),
        },
        "notification": {"onFailure": True, "onSuccess": False, "onDisable": True},
    }}


def main(apply: bool) -> None:
    load_dotenv()
    key, gh = os.environ.get("CRONJOB_API_KEY"), os.environ.get("GH_DISPATCH_TOKEN")
    missing = [n for n, v in (("CRONJOB_API_KEY", key), ("GH_DISPATCH_TOKEN", gh)) if not v]
    if missing:
        sys.exit(f".env içinde eksik: {', '.join(missing)}")
    with httpx.Client(base_url=API, headers={"Authorization": f"Bearer {key}"}, timeout=30) as c:
        r = c.get("/jobs")
        r.raise_for_status()
        existing = {j["title"] for j in r.json().get("jobs", [])}
        todo = [(title, f"{title:42} {wf:22} saat={hours} dk={minutes} gün={wdays} inputs={inputs or '-'}",
                 job_body(title, wf, inputs, hours, minutes, wdays, gh))
                for title, wf, inputs, hours, minutes, wdays in JOBS]
        title, url, hours, minutes = PING
        todo.append((title, f"{title:42} GET /health            saat={hours} dk={minutes}", ping_body(*PING)))
        for title, plan, job in todo:
            if title in existing:
                print(f"VAR    {plan}")
                continue
            if not apply:
                print(f"PLAN   {plan}")
                continue
            for wait in (0, 20, 60, 120):  # 429: hız sınırı, bekleyip tekrar dene
                time.sleep(wait)
                r = c.put("/jobs", json=job)
                if r.status_code != 429:
                    break
            print(f"{'EKLENDİ' if r.is_success else f'HATA {r.status_code}'} {plan}")
            if not r.is_success:
                print(f"       {r.text[:200]}")
            time.sleep(5)  # cron-job.org API hız sınırı


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
