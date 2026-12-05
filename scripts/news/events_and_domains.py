"""Two events: first publications, first Reddit threads + link domains, hourly peaks; domain shares."""
from pathlib import Path

import pandas as pd

CLEAN, OUT, INTERIM = Path("data/clean"), Path("data/news"), Path("data/interim")
INTERIM.mkdir(parents=True, exist_ok=True)
pd.set_option("display.width", 230)
pd.set_option("display.max_colwidth", 95)
pd.set_option("display.max_rows", 200)

NAME = r"fedorov|федоров"
BROAD = NAME + r"|defen[cs]e minister|міністр\w* оборони"
MIN_C = 5  # a thread counts as "about Fedorov" in the weighted table if it has >= this many Fedorov comments
EVENTS = {"E1 15-16 Jul": ("2026-07-15 12:00", "2026-07-16 12:00"),
          "E2 18-19 Aug": ("2026-08-18 18:00", "2026-08-19 12:00")}
PEAK_WINDOWS = {"E1 15-16 Jul": ("2026-07-15 00:00", "2026-07-17 00:00"),
                "E2 18-19 Aug": ("2026-08-18 12:00", "2026-08-20 12:00")}
DOMAIN_WINDOWS = {"14-22 Jul": ("2026-07-14", "2026-07-22"), "18-20 Aug": ("2026-08-18", "2026-08-20")}

# ---------- submissions ----------
s = pd.read_csv(CLEAN / "reddit_submissions.csv",
                usecols=["id", "subreddit", "title", "url", "domain", "score", "num_comments",
                         "datetime_local", "date_local", "is_automod"],
                dtype=str, keep_default_na=False)
s = s[s["is_automod"] != "True"].copy()
s["dt"] = pd.to_datetime(s["datetime_local"])
s["domain_clean"] = s["domain"].str.lower().str.replace(r"^(www\.|m\.|amp\.)", "", regex=True)
s.loc[s["domain_clean"].str.startswith("self."), "domain_clean"] = "(self post, no link)"
REDDIT_INTERNAL = {"reddit.com", "i.redd.it", "v.redd.it", "preview.redd.it", "redd.it"}
MERGE = {"xcancel.com": "x.com", "twitter.com": "x.com", "nitter.net": "x.com",
         "youtu.be": "youtube.com", "m.youtube.com": "youtube.com",
         "m.facebook.com": "facebook.com"}


def norm_domain(d):
    if d.startswith("/r/") or d in REDDIT_INTERNAL:
        return "(reddit: crosspost, image, video)"
    return MERGE.get(d, d)


s["domain_clean"] = s["domain_clean"].map(norm_domain)
s["strict"] = s["title"].str.contains(NAME, case=False, regex=True)
s["broad"] = s["title"].str.contains(BROAD, case=False, regex=True)

# ---------- A) first threads per event ----------
firsts = []
for ev, (a, b) in EVENTS.items():
    w = s[(s["dt"] >= a) & (s["dt"] < b) & s["broad"]].sort_values("dt").head(12)
    w = w.assign(event=ev)
    firsts.append(w)
    print(f"\n=== {ev}: first 12 threads whose title has the name or 'defense minister' ===")
    print(w[["datetime_local", "subreddit", "domain_clean", "strict", "num_comments", "title"]]
          .to_string(index=False))
    print("URLs to open and read the publication time from:")
    for _, r in w.head(6).iterrows():
        print("  ", r["datetime_local"][11:16], r["url"])
pd.concat(firsts).to_csv(OUT / "events_first_threads.csv", index=False)

# ---------- B) earliest publications per source ----------
n = pd.read_csv(OUT / "final" / "news_articles.csv", dtype=str, keep_default_na=False)
n["dt"] = pd.to_datetime(n["date"] + " " + n["time"])
n = n[n["title"].str.contains(NAME, case=False, regex=True)]
for ev, (a, b) in EVENTS.items():
    w = (n[(n["dt"] >= a) & (n["dt"] < b)].sort_values("dt")
         .drop_duplicates("source").head(15))
    print(f"\n=== {ev}: earliest headline with the name, per source "
          "(pravda = publication time, gdelt_* = time GDELT saw it) ===")
    print(w[["time", "source", "title"]].to_string(index=False))
    kw = n[(n["dt"] >= a) & (n["dt"] < b)
           & n["source"].str.contains("kyivindependent|reuters|ft\\.com|ukrinform", case=False)]
    print("Kyiv Independent / Reuters / FT / Ukrinform rows in window:", len(kw))

# ---------- comments (one pass, cached): Fedorov comments in the windows ----------
cache = INTERIM / "fedorov_comments_windows.csv"
if not cache.exists():
    parts = []
    for ch in pd.read_csv(CLEAN / "reddit_comments.csv",
                          usecols=["link_id", "subreddit", "body", "datetime_local", "date_local", "is_automod"],
                          dtype=str, keep_default_na=False, chunksize=200_000):
        m = (((ch["date_local"] >= "2026-07-14") & (ch["date_local"] <= "2026-07-22"))
             | ((ch["date_local"] >= "2026-08-18") & (ch["date_local"] <= "2026-08-20")))
        ch = ch[m & (ch["is_automod"] != "True")]
        ch = ch[ch["body"].str.contains(NAME, case=False, regex=True)]
        parts.append(ch[["link_id", "subreddit", "datetime_local", "date_local"]])
    pd.concat(parts).to_csv(cache, index=False)
c = pd.read_csv(cache, dtype=str, keep_default_na=False)
c["dt"] = pd.to_datetime(c["datetime_local"])
c["thread_id"] = c["link_id"].str.replace("t3_", "", regex=False)

# ---------- C) hourly peaks ----------
for ev, (a, b) in PEAK_WINDOWS.items():
    w = c[(c["dt"] >= a) & (c["dt"] < b)]
    h = w.groupby(w["dt"].dt.floor("h")).size()
    first20 = h[h >= 20].index.min()
    print(f"\n=== {ev}: Fedorov comments per hour ===")
    print("top 3 hours:", [(str(k)[5:16], int(v)) for k, v in h.sort_values(ascending=False).head(3).items()])
    print("first hour with >=20:", first20)
    print("comments per hour in the 6 hours before it:",
          [(str(k)[11:16], int(h.get(k, 0))) for k in pd.date_range(first20 - pd.Timedelta(hours=6), first20, freq="h")])

# ---------- D) domain shares ----------
def shares(frame, weight=None, k=12):
    x = (frame.groupby("domain_clean").size() if weight is None
         else frame.groupby("domain_clean")[weight].sum()).sort_values(ascending=False)
    t = pd.DataFrame({"n": x.head(k), "share_%": (x / x.sum() * 100).round(1).head(k)})
    if len(x) > k:
        t.loc["(other)"] = [x.iloc[k:].sum(), round(x.iloc[k:].sum() / x.sum() * 100, 1)]
    return t

tables = {}
for win, (d0, d1) in DOMAIN_WINDOWS.items():
    a = s[s["strict"] & (s["date_local"] >= d0) & (s["date_local"] <= d1)]
    print(f"\n=== {win}: link domains of threads with the name in the title "
          f"({len(a)} threads, by thread count) ===")
    tables[f"{win} | by threads"] = shares(a)
    print(tables[f"{win} | by threads"])

    cw = c[(c["date_local"] >= d0) & (c["date_local"] <= d1)]
    cnt = cw.groupby("thread_id").size().rename("fedorov_comments").reset_index()
    cnt = cnt[cnt["fedorov_comments"] >= MIN_C].merge(
        s[["id", "domain_clean"]], left_on="thread_id", right_on="id", how="left")
    cnt["domain_clean"] = cnt["domain_clean"].fillna("(thread not in submissions)")
    print(f"\n=== {win}: threads with >= {MIN_C} Fedorov comments ({len(cnt)} threads), "
          "weighted by Fedorov comments ===")
    tables[f"{win} | by comments"] = shares(cnt, weight="fedorov_comments")
    print(tables[f"{win} | by comments"])

GROUPS = {"reddit_ukr": "Ukrainian communities", "RedditUATalks": "Ukrainian communities",
          "Kyiv": "Ukrainian communities", "ukraine": "Ukraine-focused (EN)",
          "UkrainianConflict": "Ukraine-focused (EN)", "worldnews": "International",
          "europe": "International", "UkraineRussiaReport": "International"}
s["group"] = s["subreddit"].map(GROUPS)
for win, (d0, d1) in DOMAIN_WINDOWS.items():
    a = s[s["strict"] & (s["date_local"] >= d0) & (s["date_local"] <= d1)]
    print(f"\n=== {win}: top-5 link domains per group (threads with the name in the title) ===")
    for grp, g in a.groupby("group"):
        print(f"\n{grp} ({len(g)} threads)")
        print(g["domain_clean"].value_counts().head(5).to_string())

pd.concat(tables, names=["table", "domain"]).to_csv(OUT / "domains_by_window.csv")
print("\nsaved events_first_threads.csv and domains_by_window.csv")