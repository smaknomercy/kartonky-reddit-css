"""When did Pravda and Reddit first react around 15-16 July?"""
import pandas as pd

pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 110)

pr = pd.read_csv("data/news/news_articles_pravda_all.csv")
pr["is_fedorov"] = pr["is_fedorov"].astype(bool)
d = pr[pr["date"].isin(["2026-07-15", "2026-07-16"]) & pr["is_fedorov"]]
print("=== Pravda: Fedorov headlines 15-16 Jul ===")
print(d[["date", "time", "title"]].head(8).to_string(index=False))

parts = []
for ch in pd.read_csv("data/clean/reddit_comments.csv",
                      usecols=["id", "subreddit", "body", "datetime_local", "date_local", "is_automod"],
                      dtype=str, keep_default_na=False, chunksize=200_000):
    m = ch["date_local"].isin(["2026-07-15", "2026-07-16"])
    if m.any():
        parts.append(ch[m])
c = pd.concat(parts)
c = c[(c["is_automod"] != "True")
      & c["body"].str.contains("fedorov|федоров", case=False, regex=True)]
c = c.sort_values("datetime_local")
print("\n=== Reddit: first Fedorov comments from 15 Jul ===")
print(c[["datetime_local", "subreddit", "body"]]
      .assign(body=lambda x: x["body"].str[:90].str.replace("\n", " "))
      .head(12).to_string(index=False))
print("\nFedorov comments on 15 Jul by hour:")
x = c[c["date_local"] == "2026-07-15"]
print(x.groupby(x["datetime_local"].str[11:13]).size())