"""A2 step 3: one figure (GDELT articles/hour vs Reddit comments/hour) + top threads table."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

INTERIM = Path("data/interim")
CLEAN = Path("data/clean")
NEWS_FULL = Path("data/news/news_articles_gdelt.csv")   # full GDELT pull (scripts/news, step 3)
NEWS_FINAL = Path("data/news/final/news_articles.csv")  # dataset folder hw4/news/


def read_gdelt():
    """GDELT headlines: the full pull if it exists locally, otherwise the GDELT rows of the final table."""
    if NEWS_FULL.exists():
        return pd.read_csv(NEWS_FULL, dtype=str, keep_default_na=False)
    print(f"note: {NEWS_FULL} not found, using the GDELT rows of {NEWS_FINAL}")
    n = pd.read_csv(NEWS_FINAL, dtype=str, keep_default_na=False)
    return n[n["source"].str.startswith("gdelt_")].reset_index(drop=True)


OUT = Path("reports/figures/hw4")
T0, T1 = pd.Timestamp("2026-08-18 18:00"), pd.Timestamp("2026-08-20 00:00")
GROUPS = {"reddit_ukr": "Ukrainian communities", "RedditUATalks": "Ukrainian communities",
          "Kyiv": "Ukrainian communities", "ukraine": "Ukraine-focused (EN)",
          "UkrainianConflict": "Ukraine-focused (EN)", "worldnews": "International",
          "europe": "International", "UkraineRussiaReport": "International"}
COLORS = {"Ukrainian communities": "#2877d6", "Ukraine-focused (EN)": "#ee6633",
          "International": "#1aaf7a"}
EVENTS = [("2026-08-18 22:03", "22:03 Pravda publishes the address;\n22:27 first Reddit threads"),
          ("2026-08-19 17:06", "thread: Fedorov\nmulls US visit")]

# ---------- Reddit ----------
c = pd.read_csv(INTERIM / "comments_aug16_22.csv", dtype=str, keep_default_na=False)
c["dt"] = pd.to_datetime(c["datetime_local"])
c["is_fedorov"] = c["is_fedorov"] == "True"
c["is_bot"] = c["is_bot"] == "True"
f = c[c["is_fedorov"] & ~c["is_bot"]].copy()
f["group"] = f["subreddit"].map(GROUPS)
f["hour"] = f["dt"].dt.floor("h")
red = (f[(f["hour"] >= T0) & (f["hour"] < T1)]
       .pivot_table(index="hour", columns="group", values="id", aggfunc="size", fill_value=0)
       .reindex(pd.date_range(T0, T1 - pd.Timedelta(hours=1), freq="h"), fill_value=0)
       .fillna(0))

# ---------- GDELT (rough filter: drop Zaporizhzhia governor Ivan Fedorov etc.) ----------
n = read_gdelt()
n["dt"] = pd.to_datetime(n["date"] + " " + n["time"])
n["hour"] = n["dt"].dt.floor("h")
has_name = n["title"].str.contains(r"федоров|fedorov", case=False, regex=True)
# namesakes and Zaporizhzhia news; full names only: a bare "іван" / "денис" also hit "несподіванка" and
# "Денисенко" (same rule as scripts/news/fix_gdelt_relevance.py)
NOISE = r"іван федоров|иван федоров|ivan fedorov|денис федоров|запоріж|запорож|zaporizh"
OLD_NOISE = r"запоріж|запорож|zaporizh|іван|иван|денис"  # first version, kept only for the printout below
noise = n["title"].str.contains(NOISE, case=False, regex=True)
old_noise = n["title"].str.contains(OLD_NOISE, case=False, regex=True)
win = n[(n["hour"] >= T0) & (n["hour"] < T1)]
print("GDELT articles in window:", len(win),
      "| with Fedorov in title:", int(has_name[win.index].sum()),
      "| after noise filter:", int((has_name & ~noise)[win.index].sum()),
      "| with the first, bare-name filter:", int((has_name & ~old_noise)[win.index].sum()))
g = (win[has_name[win.index] & ~noise[win.index]].groupby("hour").size()
     .reindex(red.index, fill_value=0))

# ---------- figure ----------
fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1.4]})
a1.bar(g.index, g.values, width=1 / 24, align="edge", color="#7a7a7a")
a1.set_ylabel("GDELT articles / hour")
a1.set_title("GDELT: Ukrainian-source articles with 'Fedorov' in the title "
             "(rough name filter; GDELT 'seen' time, not publication time)",
             fontsize=9, loc="left")
bottom = pd.Series(0, index=red.index)
for grp in COLORS:
    if grp in red:
        a2.bar(red.index, red[grp], bottom=bottom, width=1 / 24, align="edge",
               color=COLORS[grp], label=grp)
        bottom = bottom + red[grp]
a2.set_ylabel("Reddit comments / hour")
a2.set_title("Reddit: comments mentioning Fedorov (bots excluded)", fontsize=9, loc="left")
a2.set_ylim(0, 32)
a2.legend(loc="upper center", fontsize=8)
for t, label in EVENTS:
    for ax in (a1, a2):
        ax.axvline(pd.Timestamp(t), color="black", lw=0.8, ls="--")
    a2.annotate(label, (pd.Timestamp(t), 31.5), fontsize=8, ha="left", va="top",
                xytext=(4, 0), textcoords="offset points")
a2.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m\n%H:%M"))
a2.xaxis.set_major_locator(mdates.HourLocator(byhour=range(0, 24, 6)))
a2.set_xlabel("Kyiv time, 18-19 Aug 2026")
fig.suptitle("The night of 18-19 Aug: the call for wartime elections hits Reddit and the news together",
             fontsize=11, x=0.01, ha="left")
fig.tight_layout()
fig.savefig(OUT / "spike_0819.png", dpi=170)
print("saved figure")

# ---------- top-5 threads (19 Aug, Fedorov comments) ----------
d = f[f["date_local"] == "2026-08-19"]
s = pd.read_csv(CLEAN / "reddit_submissions.csv",
                usecols=["id", "subreddit", "title", "datetime_local"],
                dtype=str, keep_default_na=False).rename(columns={"id": "thread_id"})
tot = c[(c["date_local"] == "2026-08-19") & ~c["is_bot"]].groupby("thread_id").size()
top = d.groupby("thread_id").size().sort_values(ascending=False).head(5).rename("fedorov_comments")
top = top.reset_index().merge(s, on="thread_id", how="left")
top["all_comments_19aug"] = top["thread_id"].map(tot)
top["share_of_day_%"] = (top["fedorov_comments"] / len(d) * 100).round(1)
lines = ["| # | subreddit | created (Kyiv) | Fedorov comments on 19 Aug | share | title |",
         "|---|---|---|---|---|---|"]
for i, r in top.iterrows():
    lines.append(f"| {i + 1} | r/{r['subreddit']} | {r['datetime_local'][:16]} | "
                 f"{r['fedorov_comments']} (of {r['all_comments_19aug']}) | "
                 f"{r['share_of_day_%']}% | {r['title'][:100]} |")
(Path(__file__).with_name("threads_top5.md")).write_text("\n".join(lines), encoding="utf-8")
print("\n".join(lines))
print("top-5 threads, total share of the day's Fedorov comments:",
      round(top["share_of_day_%"].sum(), 1), "%")

# ---------- eyeball the most active author (random-string username) ----------
x = d[d["author"] == d["author"].value_counts().index[0]]
print("\ncomments of the most active author:")
for _, r in x.iterrows():
    print("-", r["subreddit"], r["datetime_local"][11:16], r["body"][:140].replace("\n", " "))