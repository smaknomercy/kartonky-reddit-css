"""Finalize: inspect Pravda titles on key days, then merge GDELT + Pravda into the deliverables."""
from pathlib import Path

import pandas as pd

OUT = Path("data/news")
FINAL = OUT / "final"
FINAL.mkdir(parents=True, exist_ok=True)
pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 130)
pd.set_option("display.max_rows", 200)

pr = pd.read_csv(OUT / "news_articles_pravda_all.csv")
for c in ["is_fedorov", "is_protest", "ivan_noise"]:
    pr[c] = pr[c].astype(bool)

# ---------- 1) what did Pravda write around the spikes? ----------
def show(day, mask, label):
    d = pr[(pr["date"] == day) & mask]
    print(f"\n=== {day} | {label} | {len(d)} ===")
    print(d[["time", "title"]].to_string(index=False))

for day in ["2026-08-18", "2026-08-19"]:
    show(day, pr["is_fedorov"], "titles with Fedorov")
    show(day, pr["title"].str.contains(r"вибор|ексміністр|колишній міністр", case=False, regex=True),
         "titles with 'вибор' / ex-minister (maybe without the name)")
show("2026-07-16", pr["is_fedorov"], "titles with Fedorov")

# ---------- 2) final news_daily.csv ----------
g = pd.read_csv(OUT / "news_daily_gdelt.csv")
p = pd.read_csv(OUT / "news_daily_pravda.csv")
daily = pd.concat([g, p]).sort_values(["source", "date"])
daily["n_total"] = daily["n_total"].astype(int)
daily["n_match"] = daily["n_match"].astype(int)
daily = daily[["date", "source", "n_total", "n_match", "share"]]
daily.to_csv(FINAL / "news_daily.csv", index=False)
print("\nnews_daily.csv:", len(daily), "rows;", daily["source"].value_counts().to_dict())

# ---------- 3) final news_articles.csv ----------
ga = pd.read_csv(OUT / "news_articles_gdelt_full.csv")
ga = ga[~ga["date"].isin(["2026-07-23", "2026-08-22"])]  # window tails, not full days
pa = pd.read_csv(OUT / "news_articles_pravda.csv")
cols = ["date", "time", "source", "title", "url"]
arts = pd.concat([ga[cols], pa[cols]]).drop_duplicates("url").sort_values(["date", "time"])
arts.to_csv(FINAL / "news_articles.csv", index=False)
print("news_articles.csv:", len(arts), "rows")
print(arts["source"].str.split("_").str[0].value_counts())