"""Probe 2: check artlist dates + retry timelines with backoff."""
import json
import time
from collections import Counter
from pathlib import Path

import requests

URL = "https://api.gdeltproject.org/api/v2/doc/doc"
OUT = Path("data/news/probe_out")
START, END = "20260701000000", "20260831235959"


def get_json(params, tries=5, wait=20):
    """GET with backoff on HTTP 429."""
    for i in range(tries):
        r = requests.get(URL, params=params, timeout=60)
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                print("  200 but not JSON:", r.text[:200])
                return None
        print(f"  HTTP {r.status_code}, retry in {wait * (i + 1)}s")
        time.sleep(wait * (i + 1))
    return None


# 1) dates of the artlist we already saved
f = OUT / "artlist_fedorov.json"
arts = json.loads(f.read_text(encoding="utf-8")).get("articles", [])
dates = sorted(a["seendate"] for a in arts)
print("artlist seendate range:", dates[0], "->", dates[-1])
print("by day:", Counter(d[:8] for d in dates).most_common(10))
print("domains:", Counter(a.get("domain") for a in arts).most_common(5))

# 2) timelines, one at a time, long pauses
TESTS = {
    "timeline_fedorov": "fedorov sourcecountry:UP",
    "timeline_protest": "(protest OR rally OR cardboard) sourcecountry:UP",
}
for name, query in TESTS.items():
    print(f"\n=== {name} ===")
    time.sleep(20)
    data = get_json({
        "query": query, "mode": "timelinevolraw", "format": "json",
        "startdatetime": START, "enddatetime": END,
    })
    if not data:
        print("  failed")
        continue
    (OUT / f"{name}.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    tl = data.get("timeline", [])
    print("series:", [s.get("series") for s in tl])
    pts = tl[0].get("data", []) if tl else []
    print("points:", len(pts))
    if pts:
        print("first:", pts[0])
        print("last:", pts[-1])