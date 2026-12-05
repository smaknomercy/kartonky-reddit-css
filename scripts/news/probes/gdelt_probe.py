"""Probe: which GDELT DOC 2.0 modes work for 2026-07-01..2026-08-31."""
import json
import time
from pathlib import Path

import requests

URL = "https://api.gdeltproject.org/api/v2/doc/doc"
OUT = Path("data/news/probe_out")
OUT.mkdir(parents=True, exist_ok=True)

START = "20260701000000"
END = "20260831235959"

TESTS = {
    # name: (query, mode)
    "artlist_fedorov": ("fedorov sourcecountry:UP", "artlist"),
    "timeline_fedorov": ("fedorov sourcecountry:UP", "timelinevolraw"),
    "timeline_protest": (
        "(protest OR rally OR cardboard) sourcecountry:UP",
        "timelinevolraw",
    ),
}

for name, (query, mode) in TESTS.items():
    params = {
        "query": query,
        "mode": mode,
        "format": "json",
        "startdatetime": START,
        "enddatetime": END,
    }
    if mode == "artlist":
        params["maxrecords"] = 50
    r = requests.get(URL, params=params, timeout=60)
    print(f"\n=== {name} | HTTP {r.status_code} ===")
    text = r.text.strip()
    print("first 300 chars:", text[:300])
    try:
        data = r.json()
        (OUT / f"{name}.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        if mode == "artlist":
            print("articles:", len(data.get("articles", [])))
        else:
            series = data.get("timeline", [{}])[0].get("data", [])
            print("points:", len(series))
            if series:
                print("first:", series[0])
                print("last:", series[-1])
    except ValueError:
        print("NOT JSON (likely an error message above)")
    time.sleep(6)  # GDELT asks for ~1 request per 5 s