"""Turn the raw GDELT timeline into news_daily.csv rows and probe the 01-04 Jul gap."""
import time
from pathlib import Path

import pandas as pd
import requests

OUT = Path("data/news")
raw = pd.read_csv(OUT / "gdelt_timeline_raw.csv", parse_dates=["date"])

rows = []
for name in ["fedorov", "protest"]:
    part = pd.DataFrame({
        "date": raw["date"].dt.date,
        "source": f"gdelt_{name}",
        "n_total": raw["all_UP"],
        "n_match": raw[name],
    })
    part["share"] = (part["n_match"] / part["n_total"]).round(5)
    rows.append(part)

daily = pd.concat(rows).sort_values(["source", "date"])
daily.to_csv(OUT / "news_daily_gdelt.csv", index=False)
print(daily.groupby("source").size())

# peaks and the 19 Aug neighbourhood
for src, g in daily.groupby("source"):
    g = g.set_index("date")
    print(f"\n{src}: top 5 days by share")
    print(g.sort_values("share", ascending=False).head(5)[["n_match", "n_total", "share"]])
    print(g.loc[pd.Timestamp("2026-08-16").date():pd.Timestamp("2026-08-21").date(),
                ["n_match", "n_total", "share"]])

# gap probe: 1-4 July
time.sleep(10)
r = requests.get(
    "https://api.gdeltproject.org/api/v2/doc/doc",
    params={"query": "sourcecountry:UP (sourcelang:ukrainian OR sourcelang:english)",
            "mode": "timelinevolraw", "format": "json",
            "startdatetime": "20260701000000", "enddatetime": "20260704235959"},
    timeout=90,
)
print("\ngap probe HTTP", r.status_code)
print(r.text[:500])