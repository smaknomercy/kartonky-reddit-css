"""Probe 2: structure of a Pravda day page + Suspilne sitemap (from robots.txt)."""
import re
import time
from pathlib import Path

import requests

HEADERS = {"User-Agent": "KMA-CSS-student-project (course homework; contact: example@domain)"}
OUT = Path("data/news/probe_out")
OUT.mkdir(parents=True, exist_ok=True)

# ---------- Pravda: one day page ----------
url = "https://www.pravda.com.ua/news/date_17072026/"
html = requests.get(url, headers=HEADERS, timeout=30).text
(OUT / "pravda_20260717.html").write_text(html, encoding="utf-8")
print("saved", len(html), "chars")

links = re.findall(r'href="([^"]*/news/2026/07/17/[^"]*)"', html)
print("links to /news/2026/07/17/...:", len(links), "| unique:", len(set(links)))
print("first 3:", links[:3])
print("HH:MM patterns:", len(re.findall(r"\b\d{2}:\d{2}\b", html)))
for kw in ["page=", "pagination", "load-more", "loadmore", "next", "Показати ще"]:
    print(f"  '{kw}' in html:", kw in html)

# raw snippet around the first news link (to see title/time markup)
if links:
    i = html.find(links[0])
    print("\n--- snippet around first news link ---")
    print(html[max(0, i - 400): i + 500])

# ---------- Suspilne: robots.txt tail + sitemap ----------
time.sleep(5)
robots = requests.get("https://suspilne.media/robots.txt", headers=HEADERS, timeout=30).text
sitemaps = re.findall(r"(?im)^sitemap:\s*(\S+)", robots)
print("\n######## suspilne sitemaps from robots.txt:", sitemaps)
for sm in sitemaps[:2]:
    time.sleep(5)
    r = requests.get(sm, headers=HEADERS, timeout=30)
    print(f"\n{sm}\n  HTTP {r.status_code}, {len(r.text)} chars")
    print(r.text[:1500])