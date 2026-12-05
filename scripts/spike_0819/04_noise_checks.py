"""A2 step 4: regex false positives (Zaporizhzhia governor Ivan Fedorov) and
GDELT titles that appeared before the first Reddit thread."""
from pathlib import Path

import pandas as pd

pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 120)

c = pd.read_csv(Path("data/interim/comments_aug16_22.csv"), dtype=str, keep_default_na=False)
c["is_fedorov"] = c["is_fedorov"] == "True"
c["is_bot"] = c["is_bot"] == "True"

LOCAL = r"zaporizh|запоріж|запорож|ivan fedorov|іван федоров|denys fedorov|денис федоров"
MINISTER = (r"mykhailo|михайло|defen[cs]e|міністр|minister|election|вибор|protest|"
            r"протест|zelensk|зеленськ|syrsk|сирськ")

for day in ["2026-08-17", "2026-08-18", "2026-08-19", "2026-08-20"]:
    d = c[(c["date_local"] == day) & c["is_fedorov"] & ~c["is_bot"]]
    cand = d[d["body"].str.contains(LOCAL, case=False, regex=True)
             & ~d["body"].str.contains(MINISTER, case=False, regex=True)]
    print(f"{day}: Fedorov comments {len(d)}, likely about Ivan/Denys Fedorov or Zaporizhzhia: "
          f"{len(cand)} ({len(cand) / max(len(d), 1) * 100:.1f}%)")
    if day == "2026-08-19":
        print("\nsamples on 19 Aug:")
        for _, r in cand.head(10).iterrows():
            print("-", r["subreddit"], r["datetime_local"][11:16], r["body"][:130].replace("\n", " "))

NEWS_FULL = Path("data/news/news_articles_gdelt.csv")   # full GDELT pull (scripts/news, step 3)
if NEWS_FULL.exists():
    n = pd.read_csv(NEWS_FULL, dtype=str, keep_default_na=False)
else:  # dataset folder hw4/news/: GDELT rows of the final table
    n = pd.read_csv("data/news/final/news_articles.csv", dtype=str, keep_default_na=False)
    n = n[n["source"].str.startswith("gdelt_")]
n["dt"] = pd.to_datetime(n["date"] + " " + n["time"])
e = n[(n["dt"] >= "2026-08-18 17:00") & (n["dt"] < "2026-08-18 22:30")
      & n["title"].str.contains("федоров|fedorov", case=False, regex=True)]
print("\nGDELT titles with Fedorov, 18 Aug 17:00-22:30 (before the first Reddit thread):")
print(e[["time", "source", "title"]].to_string(index=False))