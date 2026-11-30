"""
Event timeline v2: the team timeline (task B) with fixed column names and one rule for `confidence`.

Changes against the original sheet (the original file is not modified):
  - `time (Kyiv)` -> `pub_time`: for protests it is the publication time of the report, not the time
    of the rally; for statements and decisions it is the publication time of the earliest source.
  - city names normalised (Франківськ -> Івано-Франківськ).
  - `confidence` recomputed from the source links with one rule (sheet `confidence_rule`);
    the original value is kept as `confidence_orig`.
  - events added by the lead for 23-31.07 (timeline_additions.csv, same columns as the output minus
    confidence) are appended; `origin` tells them apart (task_B / added_30.11).

Rule:
  high   = a first-party account of the actor (e.g. Zelensky's Telegram for his own decision)
           or at least two independent media outlets;
  medium = one media outlet;
  low    = only third-party social media.
Outlets: Suspilne, Ukrainska Pravda (incl. Evropeiska / Ekonomichna / Zhyttia Pravda), Ukrinform, ...
A Telegram or Facebook account counts as first-party only when its owner is named in the event.

Input : ../team/team_outputs_2/context/timeline.xlsx, ../team/team_outputs_2/context/timeline_additions.csv
Output: ../team/team_outputs_2/context/timeline_v2.xlsx (sheets: timeline, confidence_rule)
Usage : python scripts/context/timeline_v2.py [--src PATH] [--out PATH]
"""
import argparse
import re
from pathlib import Path
from urllib.parse import urlparse

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
CTX = ROOT.parent / "team" / "team_outputs_2" / "context"

CITY_FIX = {"Франківськ": "Івано-Франківськ"}
SOCIAL = {"t.me": "tg", "facebook.com": "fb", "youtube.com": "yt", "youtu.be": "yt", "x.com": "x"}
# account -> regex for the owner's name in the event text
FIRST_PARTY = {
    "tg:V_Zelenskiy_official": r"Зеленськ",
    "tg:Koretskyi_official": r"Корецьк|Уряд",
    "tg:zedigital": r"Федоров",          # Mykhailo Fedorov's own channel
    "tg:ssternenko": r"Стерненк",
    "fb:MykhailoDrapatyi": r"Драпат",
    "fb:MAlina.Mykhailova": r"Михайлов",
    "fb:kyrylo.budanov.official": r"Буданов",
}
RULE = pd.DataFrame({
    "confidence": ["high", "medium", "low"],
    "rule": ["first-party account of the actor, or >= 2 independent media outlets",
             "one media outlet",
             "only third-party social media"],
})


def source_key(url):
    """Outlet name for media, 'tg:<channel>' / 'fb:<account>' / 'yt' for social media."""
    p = urlparse(url)
    host = p.netloc.lower().removeprefix("www.").removeprefix("m.")
    if host in SOCIAL:
        kind = SOCIAL[host]
        acc = p.path.strip("/").split("/")[0] if kind in ("tg", "fb") else ""
        return f"{kind}:{acc}" if acc else kind
    if host.endswith("suspilne.media"):
        return "suspilne"
    if host.endswith("pravda.com.ua") or host.endswith("epravda.com.ua"):
        return "pravda"
    return host


def grade(row):
    keys = {source_key(u) for u in str(row["source_url"]).split() if u.startswith("http")}
    media = {k for k in keys if ":" not in k and k != "yt"}
    first = any(k in FIRST_PARTY and re.search(FIRST_PARTY[k], row["event"]) for k in keys)
    conf = "high" if first or len(media) >= 2 else "medium" if media else "low"
    return pd.Series({"confidence": conf, "n_media": len(media), "first_party": first})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", type=Path, default=CTX / "timeline.xlsx")
    ap.add_argument("--add", type=Path, default=CTX / "timeline_additions.csv")
    ap.add_argument("--out", type=Path, default=CTX / "timeline_v2.xlsx")
    args = ap.parse_args()

    t = pd.read_excel(args.src)
    t = t.rename(columns={"time (Kyiv)": "pub_time", "confidence": "confidence_orig"})
    t["date"] = pd.to_datetime(t["date"]).dt.strftime("%Y-%m-%d")
    t["pub_time"] = t["pub_time"].astype(str).str[:5]
    t["origin"] = "task_B"
    if args.add.exists():
        add = pd.read_csv(args.add, dtype=str, keep_default_na=False).assign(origin="added_30.11")
        print("added rows:", len(add))
        t = pd.concat([t, add], ignore_index=True)
    t["city"] = t["city"].replace("", pd.NA)
    t = t.sort_values(["date", "pub_time"], kind="stable").reset_index(drop=True)
    t["city"] = t["city"].replace(CITY_FIX)
    t = pd.concat([t, t.apply(grade, axis=1)], axis=1)
    t = t[["date", "pub_time", "city", "event", "type", "source_url",
           "confidence", "confidence_orig", "n_media", "first_party", "origin"]]

    print("rows:", len(t))
    print("\nconfidence, new vs original:")
    print(pd.crosstab(t["confidence"], t["confidence_orig"].fillna("(added)"), margins=True))
    print("\nby type:")
    print(pd.crosstab(t["type"], t["confidence"]))
    low = t[t["confidence"] == "low"]
    if len(low):
        print("\nlow rows:")
        print(low[["date", "pub_time", "event", "source_url"]].to_string(index=False))

    with pd.ExcelWriter(args.out, engine="openpyxl") as xw:
        t.to_excel(xw, sheet_name="timeline", index=False)
        RULE.to_excel(xw, sheet_name="confidence_rule", index=False)
    print("\nsaved", args.out)


if __name__ == "__main__":
    main()
