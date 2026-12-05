"""Daily GDELT series for Ukrainian-source news, 2026-06-28..2026-08-31 (UTC days)."""
import time
from pathlib import Path

import pandas as pd
import requests

URL = "https://api.gdeltproject.org/api/v2/doc/doc"
OUT = Path("data/news")
OUT.mkdir(parents=True, exist_ok=True)

START, END = "20260628000000", "20260831235959"

QUERIES = {
    "fedorov": "fedorov sourcecountry:UP",
    "protest": "(protest OR rally OR cardboard) sourcecountry:UP",
    # denominator: all Ukrainian-source articles (needs some non-empty filter)
    "all_UP": "sourcecountry:UP (sourcelang:ukrainian OR sourcelang:english)",
}


def get_json(params, tries=6, wait=20):
    for i in range(tries):
        r = requests.get(URL, params=params, timeout=90)
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                print("  200 but not JSON:", r.text[:200])
                return None
        print(f"  HTTP {r.status_code}, retry in {wait * (i + 1)}s")
        time.sleep(wait * (i + 1))
    return None


frames = []
for name, query in QUERIES.items():
    print(f"=== {name} ===")
    time.sleep(10)
    data = get_json({
        "query": query, "mode": "timelinevolraw", "format": "json",
        "startdatetime": START, "enddatetime": END,
    })
    if not data or not data.get("timeline"):
        print("  FAILED, skip")
        continue
    pts = data["timeline"][0]["data"]
    df = pd.DataFrame(pts)
    df["date"] = pd.to_datetime(df["date"], format="%Y%m%dT%H%M%SZ").dt.date
    df = df.rename(columns={"value": name, f"norm": f"norm_{name}"})
    print(f"  {len(df)} days, {df['date'].min()} -> {df['date'].max()}")
    frames.append(df.set_index("date"))

if frames:
    out = pd.concat(frames, axis=1)
    out.to_csv(OUT / "gdelt_timeline_raw.csv")
    print(out.head(10))
    print(out.tail(3))