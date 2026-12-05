"""Fill 3 missing days (15 Jul, 17 Aug, 20 Aug). Saves after every request."""
import time
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import requests

URL = "https://api.gdeltproject.org/api/v2/doc/doc"
OUT = Path("data/news")
PART = OUT / "news_articles_gdelt_part2.csv"
DAYS = [datetime(2026, 7, 15), datetime(2026, 8, 17), datetime(2026, 8, 20)]

done = set(pd.read_csv(PART)["query_day"]) if PART.exists() else set()

for day in DAYS:
    key = str(day.date())
    if key in done:
        print(key, "already saved, skip")
        continue
    start = day - timedelta(hours=3)  # Kyiv day start in UTC
    end = start + timedelta(hours=24) - timedelta(seconds=1)
    data = None
    for i in range(6):
        time.sleep(30 * (i + 1))
        r = requests.get(URL, params={
            "query": "fedorov sourcecountry:UP", "mode": "artlist",
            "format": "json", "maxrecords": 250, "sort": "datedesc",
            "startdatetime": start.strftime("%Y%m%d%H%M%S"),
            "enddatetime": end.strftime("%Y%m%d%H%M%S"),
        }, timeout=90)
        print(key, "HTTP", r.status_code)
        if r.status_code == 200:
            try:
                data = r.json()
            except ValueError:
                pass
            break
    if data is None:
        print(key, "FAILED, rerun later")
        continue
    arts = data.get("articles", [])
    print(key, "articles:", len(arts))
    df = pd.DataFrame([{
        "query_day": key, "seendate_utc": a["seendate"],
        "domain": a.get("domain"), "title": a.get("title"),
        "url": a["url"], "language": a.get("language"),
    } for a in arts])
    df.to_csv(PART, mode="a", header=not PART.exists(), index=False)

# merge with the first file
old = pd.read_csv(OUT / "news_articles_gdelt.csv")
new = pd.read_csv(PART)
ts = pd.to_datetime(new["seendate_utc"], format="%Y%m%dT%H%M%SZ", utc=True)
kyiv = ts.dt.tz_convert("Europe/Kyiv")
new["date"] = kyiv.dt.date.astype(str)
new["time"] = kyiv.dt.strftime("%H:%M:%S")
new["source"] = "gdelt_" + new["domain"].fillna("")
cols = ["date", "time", "source", "title", "url", "language"]
full = pd.concat([old[cols], new[cols]]).drop_duplicates("url")
full.sort_values(["date", "time"]).to_csv(
    OUT / "news_articles_gdelt_full.csv", index=False)
print(full.groupby("date").size().to_string())