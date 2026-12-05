"""Probe 3: Pravda body markup (offline) + Suspilne post-sitemaps (which cover Jul-Aug?)."""
import re
import time
from pathlib import Path

import requests

HEADERS = {"User-Agent": "KMA-CSS-student-project (course homework; contact: example@domain)"}

# ---------- Pravda: offline, on the saved page ----------
html = Path("data/news/probe_out/pravda_20260717.html").read_text(encoding="utf-8")
pat = re.compile(r'href="(https://www\.pravda\.com\.ua/news/2026/07/17/\d+/)"')
pos = [m.start() for m in pat.finditer(html)]
print("body anchors:", len(pos))
for label, i in [("FIRST", pos[0]), ("LAST", pos[-1])]:
    print(f"\n--- {label} body anchor ---")
    print(html[max(0, i - 500): i + 350])
for kw in ["pagination", "next"]:
    j = html.find(kw)
    print(f"\n--- context of '{kw}' ---")
    print(html[max(0, j - 150): j + 250])

# ---------- Suspilne: index and post-sitemaps ----------
time.sleep(5)
idx = requests.get("https://suspilne.media/suspilne/sitemap/sitemap.xml",
                   headers=HEADERS, timeout=30).text
maps = re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", idx)
print("\n######## Suspilne index:", len(maps), "sitemaps")
for loc, lm in maps:
    print(lm[:10], loc.rsplit("/", 1)[-1])

posts = [loc for loc, _ in maps if "post-sitemap" in loc][:15]
print("\n--- scanning", len(posts), "post-sitemaps ---")
for loc in posts:
    time.sleep(5)
    r = requests.get(loc, headers=HEADERS, timeout=60)
    blocks = re.findall(r"<url>(.*?)</url>", r.text, flags=re.S)
    lms = sorted(re.findall(r"<lastmod>([^<]+)</lastmod>", r.text))
    has_title = "<news:title>" in r.text
    print(f"\n{loc.rsplit('/', 1)[-1]}: HTTP {r.status_code}, {len(r.text) // 1024} KB, "
          f"{len(blocks)} urls, titles: {has_title}")
    if lms:
        print("  lastmod range:", lms[0][:10], "->", lms[-1][:10])
    if blocks:
        print("  sample:", re.sub(r"\s+", " ", blocks[0])[:300])