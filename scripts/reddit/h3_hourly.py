"""
H3 data: Fedorov comments per hour around the two news events, for the "media -> thread -> wave" chart.

  E1: the dismissal, 15.07.2026 (Ukrainska Pravda 20:02, Kyiv Independent 20:15)
  E2: Fedorov's call for elections, 18.08.2026 (Ukrainska Pravda 22:03, Kyiv Independent 22:23)

Same measure as scripts/reddit/event_study.py: comments whose body matches FEDOROV, AutoModerator and
removed texts excluded, all 8 subreddits pooled; `n` is all comments in the hour, so a rate per 10,000
can be computed. Hours are Kyiv clock hours (datetime_local floored to the hour).

Input : data/clean/reddit_comments.csv
Output: data/analysis/h3_events/hourly.csv  (event, hour, n, fed)
Usage : python scripts/reddit/h3_hourly.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
from make_annotation_sample import FEDOROV  # noqa: E402

DATA = ROOT / "data"
WINDOWS = {"E1": ("2026-07-15 08:00", "2026-07-17 06:00"),
           "E2": ("2026-08-18 10:00", "2026-08-20 08:00")}


def main():
    cols = ["body", "datetime_local", "text_removed", "is_automod"]
    parts = []
    for ch in pd.read_csv(DATA / "clean" / "reddit_comments.csv", usecols=cols, dtype=str,
                          keep_default_na=False, chunksize=300_000):
        ch = ch[(ch.text_removed != "True") & (ch.is_automod != "True")]
        dt = pd.to_datetime(ch.datetime_local)
        for ev, (a, b) in WINDOWS.items():
            m = (dt >= a) & (dt < b)
            if not m.any():
                continue
            x = pd.DataFrame({"hour": dt[m].dt.floor("h"),
                              "fed": ch.body[m].str.contains(FEDOROV, case=False, regex=True).astype(int)})
            parts.append(x.groupby("hour").agg(n=("fed", "size"), fed=("fed", "sum")).reset_index().assign(event=ev))
    h = pd.concat(parts).groupby(["event", "hour"], as_index=False)[["n", "fed"]].sum()
    full = []
    for ev, (a, b) in WINDOWS.items():
        idx = pd.DataFrame({"hour": pd.date_range(a, b, freq="h", inclusive="left"), "event": ev})
        full.append(idx.merge(h, on=["event", "hour"], how="left").fillna({"n": 0, "fed": 0}))
    h = pd.concat(full)
    h[["n", "fed"]] = h[["n", "fed"]].astype(int)
    out = DATA / "analysis" / "h3_events"
    out.mkdir(parents=True, exist_ok=True)
    h[["event", "hour", "n", "fed"]].to_csv(out / "hourly.csv", index=False)
    for ev, g in h.groupby("event"):
        top = g.nlargest(3, "fed")
        print(ev, "| Fedorov comments:", int(g.fed.sum()), "| top hours:",
              [(str(t)[5:16], int(f)) for t, f in zip(top.hour, top.fed)],
              "| first hour >= 20:", str(g[g.fed >= 20].hour.min())[5:16])
    print("saved", out / "hourly.csv")


if __name__ == "__main__":
    main()
