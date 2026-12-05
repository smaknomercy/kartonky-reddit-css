"""GDELT artlist per day (UTC window shifted to cover Kyiv days) -> news_articles_gdelt.csv."""
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

URL = "https://api.gdeltproject.org/api/v2/doc/doc"
OUT = Path("data/news")
OUT.mkdir(parents=True, exist_ok=True)

# priority days first: peak, secondary wave, 19 Aug spike
DAYS = (
    [datetime(2026, 7, d) for d in range(14, 23)]
    + [datetime(2026, 8, d) for d in range(17, 22)]
)
QUERY = "fedorov sourcecountry:UP"


def get_json(params, tries=6, wait=20):
    for i in range(tries):
        r = requests.get(URL, params=params, timeout=90)
        if r.status_code == 200:
            try:
                return r.json()
            except ValueError:
                return None
        print(f"  HTTP {r.status_code}, retry in {wait * (i + 1)}s")
        time.sleep(wait * (i + 1))
    return None


rows = []
for day in DAYS:
    # Kyiv day D = UTC D-1 21:00 .. D 20:59 (summer, UTC+3)
    start = day - timedelta(hours=3)
    end = start + timedelta(hours=24) - timedelta(seconds=1)
    print(day.date(), "...")
    time.sleep(10)
    data = get_json({
        "query": QUERY, "mode": "artlist", "format": "json",
        "maxrecords": 250, "sort": "datedesc",
        "startdatetime": start.strftime("%Y%m%d%H%M%S"),
        "enddatetime": end.strftime("%Y%m%d%H%M%S"),
    })
    arts = (data or {}).get("articles", [])
    print("  articles:", len(arts))
    for a in arts:
        rows.append({
            "seendate_utc": a["seendate"], "domain": a.get("domain"),
            "title": a.get("title"), "url": a["url"],
            "language": a.get("language"),
        })

df = pd.DataFrame(rows).drop_duplicates("url")
ts = pd.to_datetime(df["seendate_utc"], format="%Y%m%dT%H%M%SZ", utc=True)
kyiv = ts.dt.tz_convert("Europe/Kyiv")
df["date"] = kyiv.dt.date
df["time"] = kyiv.dt.strftime("%H:%M:%S")
df["source"] = "gdelt_" + df["domain"].fillna("")
df = df.sort_values(["date", "time"])
df[["date", "time", "source", "title", "url", "language"]].to_csv(
    OUT / "news_articles_gdelt.csv", index=False)
print(df.groupby("date").size())