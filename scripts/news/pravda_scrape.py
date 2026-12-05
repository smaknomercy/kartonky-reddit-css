"""Ukrainska Pravda: Kyiv-day archive pages -> daily counts + matching titles."""
import re
import time
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests
from bs4 import BeautifulSoup

HEADERS = {"User-Agent": "KMA-CSS-student-project (course homework; contact: example@domain)"}
HTML_DIR = Path("data/news/probe_out/pravda_html")
OUT = Path("data/news")
HTML_DIR.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

START, END = date(2026, 6, 28), date(2026, 8, 31)
RX = {
    "fedorov": re.compile(r"fedorov|федоров", re.I),
    "protest": re.compile(r"protest|rally|демонстрац|протест|мітинг|митинг|картонк|cardboard", re.I),
}
NOISE = re.compile(r"іван федоров|ivan fedorov|ів\. федоров", re.I)


def fetch(day):
    f = HTML_DIR / f"{day:%Y%m%d}.html"
    if f.exists():
        return f.read_text(encoding="utf-8")
    url = f"https://www.pravda.com.ua/news/date_{day:%d%m%Y}/"
    for i in range(5):
        time.sleep(5)
        r = requests.get(url, headers=HEADERS, timeout=30)
        if r.status_code == 200:
            f.write_text(r.text, encoding="utf-8")
            return r.text
        print(f"  {day} HTTP {r.status_code}, retry {i + 1}")
        if r.status_code == 403:
            break
        time.sleep(20 * (i + 1))
    return None


def parse(html):
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for blk in soup.select("div.article_news_list"):
        t = blk.select_one(".article_time")
        a = blk.select_one(".article_title a")
        if t and a:
            out.append((t.get_text(strip=True), a.get_text(" ", strip=True), a.get("href", "")))
    return out


rows, failed = [], []
day = START
while day <= END:
    html = fetch(day)
    if html is None:
        print(day, "FAILED")
        failed.append(day)
    else:
        items = parse(html)
        print(day, "items:", len(items))
        for tm, title, url in items:
            rows.append({"date": str(day), "time": tm + ":00", "source": "pravda",
                         "title": title, "url": url})
    day += timedelta(days=1)

df = pd.DataFrame(rows).drop_duplicates(["date", "url"])
df["is_fedorov"] = df["title"].str.contains(RX["fedorov"])
df["is_protest"] = df["title"].str.contains(RX["protest"])
df["ivan_noise"] = df["title"].str.contains(NOISE)
df.to_csv(OUT / "news_articles_pravda_all.csv", index=False)
cols = ["date", "time", "source", "title", "url"]
df[df["is_fedorov"] | df["is_protest"]][cols].to_csv(OUT / "news_articles_pravda.csv", index=False)

# ---- daily table ----
mins = pd.to_timedelta(df["time"]).dt.total_seconds() / 60
df["minute"] = mins
g = df.groupby("date")
stats = pd.DataFrame({
    "n_total": g.size(),
    "fedorov": g["is_fedorov"].sum(),
    "protest": g["is_protest"].sum(),
    "ivan_noise": g["ivan_noise"].sum(),
    "first": g["minute"].min() / 60,
    "last": g["minute"].max() / 60,
    "max_gap_h": g["minute"].apply(lambda m: m.sort_values().diff().max() / 60),
}).round(1)

parts = []
for name in ["fedorov", "protest"]:
    p = pd.DataFrame({"date": stats.index, "source": f"pravda_{name}",
                      "n_total": stats["n_total"].values, "n_match": stats[name].astype(int).values})
    p["share"] = (p["n_match"] / p["n_total"]).round(5)
    parts.append(p)
daily = pd.concat(parts).sort_values(["source", "date"])
daily.to_csv(OUT / "news_daily_pravda.csv", index=False)

pd.set_option("display.width", 200)
pd.set_option("display.max_rows", 100)
print("\nfailed days:", failed)
print("\nn_total per day: min/median/max =", stats["n_total"].min(),
      stats["n_total"].median(), stats["n_total"].max())
print("\n=== suspicious days (n_total < 50 or gap > 4h or starts after 03:00 / ends before 21:00) ===")
print(stats[(stats["n_total"] < 50) | (stats["max_gap_h"] > 4)
            | (stats["first"] > 3) | (stats["last"] < 21)])
print("\n=== key windows ===")
print(stats.loc[["2026-07-14", "2026-07-15", "2026-07-16", "2026-07-17", "2026-07-18",
                 "2026-07-21", "2026-08-17", "2026-08-18", "2026-08-19", "2026-08-20"]])
top = daily[daily["source"] == "pravda_fedorov"].sort_values("share", ascending=False).head(5)
print("\n=== top-5 days by Fedorov share ===")
print(top)