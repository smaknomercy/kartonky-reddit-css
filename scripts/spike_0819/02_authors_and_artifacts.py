"""A2 step 2: hourly shape, who wrote the 19 Aug comments, artifact checks."""
from pathlib import Path

import pandas as pd

CLEAN = Path("data/clean")
INTERIM = Path("data/interim")
DAY = "2026-08-19"
GROUPS = {"reddit_ukr": "UA", "RedditUATalks": "UA", "Kyiv": "UA",
          "ukraine": "EN", "UkrainianConflict": "EN",
          "worldnews": "INT", "europe": "INT", "UkraineRussiaReport": "INT"}
TOP_THREADS = ["1vrzd66", "1vrzbof", "1vsdibk", "1vsnfli", "1vs1r4b"]

pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 80)
pd.set_option("display.max_rows", 200)

c = pd.read_csv(INTERIM / "comments_aug16_22.csv", dtype=str, keep_default_na=False)
for col in ["is_fedorov", "is_bot", "author_deleted"]:
    c[col] = c[col] == "True"
c["dt"] = pd.to_datetime(c["datetime_local"])

# ---------- 0) first date each author appears in our data (whole Jul-Aug) ----------
cache = INTERIM / "author_first_date.csv"
if not cache.exists():
    print("building author first-seen table (one pass over the big file)...")
    mins = []
    for ch in pd.read_csv(CLEAN / "reddit_comments.csv", usecols=["author", "date_local"],
                          dtype=str, keep_default_na=False, chunksize=500_000):
        mins.append(ch.groupby("author")["date_local"].min())
    pd.concat(mins).groupby(level=0).min().rename("first_date").to_csv(cache)
first = pd.read_csv(cache, dtype=str, keep_default_na=False).set_index("author")["first_date"]

# ---------- 1) hourly shape, 18 Aug 12:00 - 19 Aug 24:00 ----------
f = c[c["is_fedorov"] & ~c["is_bot"]].copy()
f["group"] = f["subreddit"].map(GROUPS)
f["hour"] = f["dt"].dt.floor("h")
h = f[(f["hour"] >= "2026-08-18 12:00") & (f["hour"] < "2026-08-20 00:00")]
print("\n=== Fedorov comments per hour (Kyiv time) ===")
print(h.pivot_table(index="hour", columns="group", values="id",
                    aggfunc="size", fill_value=0))

s = pd.read_csv(CLEAN / "reddit_submissions.csv",
                usecols=["id", "subreddit", "title", "datetime_local"],
                dtype=str, keep_default_na=False)
t = s[s["id"].isin(TOP_THREADS)].copy()
t["title"] = t["title"].str[:80]
print("\n=== when the top-5 threads were created (Kyiv time) ===")
print(t[["id", "subreddit", "datetime_local", "title"]].sort_values("datetime_local").to_string(index=False))

# ---------- 2) who wrote ----------
base = f[~f["author_deleted"]].copy()
base["new"] = base["author"].map(first) == base["date_local"]
g = base.groupby("date_local")
per_day = pd.DataFrame({
    "comments": g.size(),
    "authors": g["author"].nunique(),
    "new_authors": base[base["new"]].groupby("date_local")["author"].nunique(),
}).fillna(0)
per_day["new_share_%"] = (per_day["new_authors"] / per_day["authors"] * 100).round(1)
per_day["comments_per_author"] = (per_day["comments"] / per_day["authors"]).round(2)
print("\n=== Fedorov authors per day (new = first comment in our data that day) ===")
print(per_day)

d = base[base["date_local"] == DAY]
top = d.groupby("author").agg(
    n=("id", "size"),
    subs=("subreddit", lambda x: ",".join(sorted(set(x)))),
    first_seen=("author", lambda x: first.get(x.iloc[0], "?")),
).sort_values("n", ascending=False).head(10)
print("\n=== top-10 authors of Fedorov comments on 19 Aug ===")
print(top)
print("top-5 authors' share of the day's Fedorov comments:",
      round(top["n"].head(5).sum() / len(d) * 100, 1), "%")

raw19 = f[f["date_local"] == DAY]
print("deleted-author share among 19 Aug Fedorov comments:",
      round(raw19["author_deleted"].mean() * 100, 1), "%")
bots = c[(c["date_local"] == DAY)
         & c["author"].str.contains(r"bot$|_bot|^bot_", case=False, regex=True)]
print("\nbot-like author names on 19 Aug (any topic):")
print(bots.groupby("author").size().sort_values(ascending=False).head(10))

# ---------- 3) collection artifacts ----------
print("\n=== artifact checks ===")
print("duplicate comment ids in window:", c["id"].duplicated().sum())

fd = raw19.copy()
rep = fd[fd["body"].str.len() > 30].groupby("body").size()
rep = rep[rep > 1].sort_values(ascending=False).head(5)
print("repeated Fedorov comment texts on 19 Aug (>30 chars):", len(rep))
print(rep.rename(lambda x: x[:70]))

day_all = c[(c["date_local"] == DAY) & ~c["is_bot"]]
pm_all = day_all.groupby(day_all["dt"].dt.floor("min")).size()
pm_f = fd.groupby(fd["dt"].dt.floor("min")).size()
print(f"\nall comments per minute on 19 Aug: median {pm_all.median():.0f}, max {pm_all.max()}")
print("top-5 minutes for Fedorov comments:")
print(pm_f.sort_values(ascending=False).head(5))

nb = c[~c["is_bot"]]
sh = nb.pivot_table(index="date_local", columns="subreddit", values="id",
                    aggfunc="size", fill_value=0)
print("\nsubreddit share of all comments per day, %:")
print((sh.div(sh.sum(axis=1), axis=0) * 100).round(1))

# ---------- 4) a competing event: new ministers on 18-19 Aug? ----------
other = nb[nb["body"].str.contains(r"khmara|хмара|sybiha|сибіг", case=False, regex=True)]
print("\ncomments mentioning Khmara/Sybiha per day:")
print(other.groupby("date_local").size())