"""Pravda (offline, cached HTML): sections, is_relevant / topic, filtered daily series.
Run once -> edit data/news/pravda_protest_review.csv (column is_relevant) -> run again."""
import re
import shutil
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd
from bs4 import BeautifulSoup

HTML_DIR = Path("data/news/probe_out/pravda_html")
OUT = Path("data/news")
FINAL = OUT / "final"
REVIEW = OUT / "pravda_protest_review.csv"
pd.set_option("display.width", 220)
pd.set_option("display.max_colwidth", 110)
pd.set_option("display.max_rows", 200)

FEDOROV = re.compile(r"fedorov|федоров", re.I)
PROTEST = re.compile(r"protest|rally|демонстрац|протест|мітинг|митинг|картонк|cardboard", re.I)
IVAN = re.compile(r"іван федоров|ivan fedorov|ів\. федоров", re.I)
UKR = re.compile(r"федоров|сирськ|зеленськ|україн|київ|києв|львів|харків|одес|дніпр|"
                 r"картонк|міноборон|генштаб|зсу|майдан|верховн", re.I)
FOREIGN = re.compile(r"сша|америк|трамп|вашингтон|лос-анджелес|нью-йорк|франці|париж|німеч|берлін|"
                     r"британ|лондон|італі|іспані|польщ|варшав|грузі|тбілісі|сербі|белград|вірмені|"
                     r"ірані|ізраїл|палестин|туреч|китай|гонконг|індії|пакистан|аргентин|бразил|кенії|"
                     r"білорус|мінськ|яблуко|венесуел|ліван|афганістан|японі|канад|європ|европ", re.I)
# full names only: bare "іван" / "денис" also matched "несподіванка" and "Денисенко"
GDELT_NOISE = re.compile(r"іван федоров|иван федоров|ivan fedorov|денис федоров|запоріж|запорож|zaporizh", re.I)

# ---------- 1) all items from the cached day pages ----------
rows = []
for f in sorted(HTML_DIR.glob("*.html")):
    day = pd.to_datetime(f.stem, format="%Y%m%d").date()
    soup = BeautifulSoup(f.read_text(encoding="utf-8"), "html.parser")
    for b in soup.select("div.article_news_list"):
        t, a = b.select_one(".article_time"), b.select_one(".article_title a")
        if t and a:
            rows.append({"date": str(day), "time": t.get_text(strip=True) + ":00",
                         "title": a.get_text(" ", strip=True), "url": a.get("href", "")})
df = pd.DataFrame(rows).drop_duplicates(["date", "url"]).reset_index(drop=True)
u = df["url"].map(urlparse)
df["host"] = u.map(lambda p: p.netloc.replace("www.", ""))
df["section"] = df["host"] + "/" + u.map(lambda p: p.path.strip("/").split("/")[0])
df["is_main_news"] = df["section"].eq("pravda.com.ua/news")

print("items:", len(df), "| days:", df["date"].nunique())
print("\nsections, % of all items:")
print((df["section"].value_counts(normalize=True) * 100).round(1).head(10))
print("\nmain news per day: min/median/max =", df[df["is_main_news"]].groupby("date").size().agg(["min", "median", "max"]).tolist())

# ---------- 2) flags ----------
t = df["title"]
df["is_fedorov"] = t.str.contains(FEDOROV)
df["is_protest"] = t.str.contains(PROTEST)
df["ivan_noise"] = t.str.contains(IVAN)
foreign, ukr = t.str.contains(FOREIGN), t.str.contains(UKR)

# draft relevance: Fedorov headlines are relevant unless about Ivan Fedorov;
# protest-only headlines are not relevant if they look foreign and show no Ukrainian marker
df["is_relevant"] = True
df.loc[df["is_fedorov"], "is_relevant"] = ~df.loc[df["is_fedorov"], "ivan_noise"]
df.loc[df["is_protest"] & ~df["is_fedorov"] & foreign & ~ukr, "is_relevant"] = False

df["topic"] = ""
df.loc[df["is_fedorov"] & df["is_protest"], "topic"] = "both"
df.loc[df["is_fedorov"] & ~df["is_protest"], "topic"] = "fedorov"
df.loc[~df["is_fedorov"] & df["is_protest"], "topic"] = "protest"

# ---------- 3) manual review of protest-only headlines ----------
prot = df[df["topic"] == "protest"][["date", "time", "title", "url", "is_relevant"]]
if not REVIEW.exists():
    prot.to_csv(REVIEW, index=False)
    print(f"\nWROTE {REVIEW}: {len(prot)} protest-only headlines. Open it, fix `is_relevant`"
          " (True = about protests in/for Ukraine, False = foreign or unrelated), then run again.")
rev = pd.read_csv(REVIEW)
rev["is_relevant"] = rev["is_relevant"].astype(str).str.strip().str.lower().map({"true": True, "false": False})
manual = df["url"].map(dict(zip(rev["url"], rev["is_relevant"])))
df["is_relevant"] = manual.where(manual.notna(), df["is_relevant"]).astype(bool)

print("\nprotest headlines: raw", int(df["is_protest"].sum()),
      "| relevant", int((df["is_protest"] & df["is_relevant"]).sum()))
print("fedorov headlines: raw", int(df["is_fedorov"].sum()),
      "| relevant", int((df["is_fedorov"] & df["is_relevant"]).sum()))

# ---------- 4) filtered daily series, two denominators ----------
days = sorted(df["date"].unique())

def series(name, match, base):
    tot = df[base].groupby("date").size()
    hit = df[base & match].groupby("date").size()
    o = pd.DataFrame({"date": days, "source": name})
    o["n_total"] = o["date"].map(tot).fillna(0).astype(int)
    o["n_match"] = o["date"].map(hit).fillna(0).astype(int)
    o["share"] = (o["n_match"] / o["n_total"]).round(5)
    return o

everything = pd.Series(True, index=df.index)
rel_f, rel_p = df["is_fedorov"] & df["is_relevant"], df["is_protest"] & df["is_relevant"]
parts = [series("pravda_fedorov_rel", rel_f, everything),
         series("pravda_protest_rel", rel_p, everything),
         series("pravda_main_fedorov_rel", rel_f, df["is_main_news"]),
         series("pravda_main_protest_rel", rel_p, df["is_main_news"])]

key = ["2026-07-15", "2026-07-16", "2026-07-17", "2026-07-18", "2026-07-21", "2026-08-18", "2026-08-19"]
cmp = pd.concat(parts).pivot(index="date", columns="source", values="share")
print("\nshare, % (all page items vs main news only):")
print((cmp.loc[key] * 100).round(1))

# ---------- 5) write deliverables (v1 files are kept as backups) ----------
for name in ["news_daily.csv", "news_articles.csv"]:
    if not (FINAL / name.replace(".csv", "_v1.csv")).exists():
        shutil.copy(FINAL / name, FINAL / name.replace(".csv", "_v1.csv"))

daily = pd.read_csv(FINAL / "news_daily.csv")
daily = daily[~daily["source"].str.endswith("_rel")]
pd.concat([daily] + parts).sort_values(["source", "date"]).to_csv(FINAL / "news_daily.csv", index=False)

arts = pd.read_csv(FINAL / "news_articles.csv")
arts = arts.drop(columns=[c for c in ["is_relevant", "topic", "section"] if c in arts.columns])
info = df.drop_duplicates("url").set_index("url")[["is_relevant", "topic", "section"]]
arts = arts.join(info, on="url")
g = ~arts["source"].eq("pravda")  # GDELT list comes from the Fedorov query
title = arts.loc[g, "title"].fillna("")
arts.loc[g, "is_relevant"] = title.str.contains(FEDOROV) & ~title.str.contains(GDELT_NOISE)
arts.loc[g, "topic"] = "fedorov"
arts.to_csv(FINAL / "news_articles.csv", index=False)
print("\nsaved news_daily.csv and news_articles.csv; relevant rows by source:")
print(arts.assign(src=arts["source"].str.split("_").str[0]).groupby("src")["is_relevant"].agg(["sum", "size"]))