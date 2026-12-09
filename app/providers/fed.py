"""Fed'in resmi RSS akışları: duyurular (FOMC kararları dahil) ve konuşmalar. Ücretsiz, anahtar gerekmez."""
import hashlib
import xml.etree.ElementTree as ET
from datetime import timezone
from email.utils import parsedate_to_datetime

import httpx

FEEDS = {
    "Fed duyuru": "https://www.federalreserve.gov/feeds/press_all.xml",
    "Fed konuşma": "https://www.federalreserve.gov/feeds/speeches.xml",
}


def fed_news(client: httpx.Client) -> list[dict]:
    out = []
    for source, url in FEEDS.items():
        r = client.get(url, headers={"User-Agent": "finanstool/1.0"}, follow_redirects=True)
        r.raise_for_status()
        for it in ET.fromstring(r.content).iter("item"):
            title, link, pub = (it.findtext(k, "").strip() for k in ("title", "link", "pubDate"))
            if not (title and link and pub):
                continue
            out.append({
                "ext_id": hashlib.sha1(link.encode()).hexdigest()[:32], "headline": title,
                "summary": (it.findtext("description") or "").strip(), "source": source, "url": link, "related": "",
                "published_at": parsedate_to_datetime(pub).astimezone(timezone.utc).replace(tzinfo=None),
            })
    return out
