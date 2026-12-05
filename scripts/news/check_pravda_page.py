"""Is the Pravda day page complete? Offline checks on saved pages + one look at sitemap.xml."""
import json
import re
import time
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "KMA-CSS-student-project (course homework; contact: a.pihuliak@ukma.edu.ua)"}
HTML_DIR = Path("data/news/probe_out/pravda_html")
DAYS = ["20260717", "20260802", "20260819"]  # busy weekday, a quiet Sunday, spike day

for d in DAYS:
    html = (HTML_DIR / f"{d}.html").read_text(encoding="utf-8")
    soup = BeautifulSoup(html, "html.parser")
    print(f"\n################ {d} ################")

    # 1) what the page lists
    items = []
    for b in soup.select("div.article_news_list"):
        t, a = b.select_one(".article_time"), b.select_one(".article_title a")
        if t and a:
            items.append((t.get_text(strip=True), a.get("href", "")))
    urls = [u for _, u in items]
    print("items:", len(items), "| unique urls:", len(set(urls)))
    kinds = Counter()
    for u in urls:
        p = urlparse(u)
        seg = p.path.strip("/").split("/")[0] if p.path.strip("/") else ""
        kinds[f"{p.netloc.replace('www.', '')}/{seg}"] += 1
    print("by host/section:", kinds.most_common(8))
    n_news = sum(1 for u in urls if re.search(r"/news/\d{4}/\d{2}/\d{2}/", u))
    print("urls like /news/YYYY/MM/DD/:", n_news)

    # 2) JSON-LD list size
    for s in soup.find_all("script", type="application/ld+json"):
        try:
            data = json.loads(s.string or "")
        except ValueError:
            continue
        lst = (data.get("mainEntity") or {}).get("itemListElement") if isinstance(data, dict) else None
        if lst:
            print("JSON-LD ItemList length:", len(lst))

    # 3) pagination / load-more traces
    print("pagination block anchors:")
    for el in soup.select('[class*="pagination"]'):
        for a in el.find_all("a"):
            print("   ", a.get("class"), a.get("href"))
    hits = Counter(m.lower() for m in re.findall(
        r"(?i)(load[_-]?more|show[_-]?more|infinite|next_page|data-page|page_\d+|\?page=\d+)", html))
    print("load-more / page tokens in html:", dict(hits))

    # 4) items per hour (a truncated page would show a flat cut)
    hours = Counter(t[:2] for t, _ in items)
    print("items per hour:", " ".join(f"{h}:{hours[h]}" for h in sorted(hours)))

# 5) sitemap index (allowed in robots.txt): does it list per-day files?
time.sleep(5)
r = requests.get("https://www.pravda.com.ua/sitemap/sitemap.xml", headers=HEADERS, timeout=30)
print("\n######## sitemap.xml HTTP", r.status_code, len(r.text), "chars")
locs = re.findall(r"<loc>([^<]+)</loc>", r.text)
print("entries:", len(locs))
print("first 5:", locs[:5])
print("containing 2026-07 / 2026/07 / 202607:", [u for u in locs if re.search(r"2026[-/]?07", u)][:10])