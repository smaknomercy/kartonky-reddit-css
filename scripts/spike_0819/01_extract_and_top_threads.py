"""A2 step 1: cut 16-22 Aug out of the big comments file, list top threads on 19 Aug."""
from pathlib import Path

import pandas as pd

CLEAN = Path("data/clean")
INTERIM = Path("data/interim")  # not committed (data stays out of the repo)
INTERIM.mkdir(parents=True, exist_ok=True)

DAY = "2026-08-19"
WINDOW = ("2026-08-16", "2026-08-22")
FEDOROV = r"fedorov|федоров"
COLS = ["id", "link_id", "subreddit", "author", "score", "body",
        "datetime_local", "date_local", "text_removed",
        "is_top_level", "author_deleted", "is_automod"]

# 1) stream the big file, keep only the window
parts = []
for chunk in pd.read_csv(CLEAN / "reddit_comments.csv", usecols=COLS,
                         dtype=str, keep_default_na=False, chunksize=200_000):
    m = chunk["date_local"].between(*WINDOW)
    if m.any():
        parts.append(chunk[m])
c = pd.concat(parts, ignore_index=True)
c["thread_id"] = c["link_id"].str.replace("t3_", "", regex=False)
c["is_fedorov"] = c["body"].str.contains(FEDOROV, case=False, regex=True)
c["is_bot"] = c["is_automod"] == "True"
c.to_csv(INTERIM / "comments_aug16_22.csv", index=False)
print("rows in window:", len(c))

# 2) submissions: thread id -> title, subreddit, date
s = pd.read_csv(CLEAN / "reddit_submissions.csv",
                usecols=["id", "subreddit", "title", "date_local"],
                dtype=str, keep_default_na=False)
s = s.rename(columns={"id": "thread_id", "subreddit": "sub",
                      "title": "title", "date_local": "thread_date"})

# 3) per-day overview (bots excluded)
nb = c[~c["is_bot"]]
daily = nb.groupby("date_local").agg(
    comments=("id", "size"), fedorov=("is_fedorov", "sum"))
daily["fedorov_per_10k"] = (daily["fedorov"] / daily["comments"] * 1e4).round(1)
print("\n=== per day ===")
print(daily)

# 4) 19 Aug: which subreddits carry the Fedorov comments
d = nb[nb["date_local"] == DAY]
print("\n=== 19 Aug, Fedorov comments by subreddit ===")
print(d[d["is_fedorov"]].groupby("subreddit").size().sort_values(ascending=False))

# 5) top-5 threads on 19 Aug: by Fedorov comments and by all comments
def top(df, n=5):
    g = df.groupby("thread_id").size().rename("n").reset_index()
    g = g.merge(s, on="thread_id", how="left")
    g["title"] = g["title"].fillna("(submission not in dataset)").str[:90]
    return g.sort_values("n", ascending=False).head(n)

pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 95)
print("\n=== top-5 threads on 19 Aug by Fedorov comments ===")
print(top(d[d["is_fedorov"]])[["n", "sub", "thread_date", "title", "thread_id"]])
print("\n=== top-5 threads on 19 Aug by ALL comments ===")
print(top(d)[["n", "sub", "thread_date", "title", "thread_id"]])