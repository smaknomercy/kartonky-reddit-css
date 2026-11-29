"""
Topic dynamics: what the street and Reddit talked about day by day, and posters by city (HW4, RQ1/RQ2).
The lecturer asked for the shares of poster topics day by day and by city, on one axis with the
Reddit topics, to see whether topics move from the street to online and back.

Topics: classes of the annotation scheme with acceptable human agreement (TOPICS), as the share of
on-topic units. Labels: LLM (latest prompt, Fedorov name rule), as in rq2_compare.py.

Posters
  Every poster with text counts (a slogan carried by several people counts several times); the label
  of a text is the label of its unique text (llm_label.all_units() deduplicates by text_norm).
  Possible re-uploads (possible_reupload) are dropped.
  Days: only posters with a reliable date (date_reliable: event date or EXIF), mostly 16-22.07.
  Robustness: all posters by upload date (an upper bound of the event date, lags by 1-3 days).
Reddit
  Comments of the LLM pool (Fedorov in the comment or in the thread title), 01.07-31.08, all three
  groups pooled and by group (ua, ua_en, intl).
Periods
  Reddit: 01-15.07 (before the protests; the dismissal is on the evening of 15.07), 16-22.07,
  23-31.07, August. Posters: 16-22.07, 23-31.07, August.
Cities
  Posters of all dates by city: Kyiv, Lviv, Kharkiv, Odesa, Dnipro, other Ukrainian cities, abroad.
Correction
  `share` is the LLM share. `share_adj` moves it by the PPI correction of the source from
  data/analysis/rq2_corrected_all/shares.csv on the log-odds scale:
  logit(adj) = logit(share) + logit(corrected) - logit(LLM), whole-corpus values. It assumes the LLM
  error (in odds) is the same every day and in every city. Overall levels then match the RQ2 text,
  shares stay in [0, 1] and a share of 0 stays 0 (an additive shift would turn 0% into 7%).
  The order of days and cities is the same for both. CIs are for `share` (sampling only).
CI
  95% percentile bootstrap: posters resampled one by one, comments by thread (link_id).

Output: data/analysis/topics_v1/
  daily.csv    source (poster / reddit / reddit_ua / ...), date, topic, n, share, ci_lo, ci_hi, share_adj
  periods.csv  source (also poster_upload), period, topic, n, share, ci_lo, ci_hi, share_adj
  cities.csv   city, topic, n, share, ci_lo, ci_hi, share_adj; plus "Київ - решта" differences
  report.md    the tables in words (Ukrainian)

Usage: python scripts/analysis/topic_dynamics.py [--b 1000] [--min-n 20]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
import validate as V  # noqa: E402
from llm_label import all_units  # noqa: E402
from make_annotation_sample import CLEAN, SUB_GROUP, comment_pool  # noqa: E402

DATA = ROOT / "data"
TOPICS = [  # field, class, Ukrainian label
    ("has_demand", "1", "будь-яка вимога"),
    ("demand_main", "return_fedorov", "вимога: повернути Федорова"),
    ("demand_main", "dismiss_syrskyi", "вимога: звільнити Сирського"),
    ("target_fedorov", "1", "адресат: Федоров"),
    ("target_syrskyi", "1", "адресат: Сирський"),
    ("target_zelensky", "1", "адресат: Зеленський"),
    ("speech_act", "demand", "тип: вимога"),
    ("speech_act", "rally", "тип: заклик"),
    ("speech_act", "outrage", "тип: обурення"),
    ("speech_act", "discussion", "тип: обговорення"),
    ("irony", "1", "іронія"),
    ("sentiment", "negative", "негативна тональність"),
]
TOPIC_ID = [f"{f}={c}" for f, c, _ in TOPICS]
TOPIC_UA = dict(zip(TOPIC_ID, [t[2] for t in TOPICS]))
REDDIT_PERIODS = [("01-15.07", "2026-07-01", "2026-07-15"), ("16-22.07", "2026-07-16", "2026-07-22"),
                  ("23-31.07", "2026-07-23", "2026-07-31"), ("серпень", "2026-08-01", "2026-08-31")]
POSTER_PERIODS = REDDIT_PERIODS[1:]
BIG_CITIES = ["Київ", "Львів", "Харків", "Одеса", "Дніпро"]


def indicators(df):
    """(units, topics) 0/1 among on-topic units; the caller keeps on-topic units only."""
    return np.column_stack([(df[f] == c).values.astype(float) for f, c, _ in TOPICS])


def period_of(dates, periods):
    out = pd.Series("", index=dates.index)
    for name, a, b in periods:
        out[dates.between(a, b)] = name
    return out


def boot(X, clusters, b, rng):
    """Point shares and 95% CIs with clusters resampled. X: (n, topics)."""
    cl, inv = np.unique(clusters, return_inverse=True)
    point = X.mean(0)
    if len(cl) < 2:
        return point, np.full_like(point, np.nan), np.full_like(point, np.nan)
    draws = rng.multinomial(len(cl), np.full(len(cl), 1 / len(cl)), size=b)[:, inv]
    shares = (draws @ X) / np.maximum(draws.sum(1), 1)[:, None]
    lo, hi = np.percentile(shares, [2.5, 97.5], axis=0)
    return point, lo, hi, shares


def table(d, keys, b, rng, keep_boot=False):
    rows, boots = [], {}
    for key, x in d.groupby(keys):
        key = key if isinstance(key, tuple) else (key,)
        r = boot(indicators(x), x.cluster.values, b, rng)
        point, lo, hi = r[:3]
        if keep_boot and len(r) == 4:
            boots[key] = r[3]
        for j, t in enumerate(TOPIC_ID):
            rows.append({**dict(zip(keys, key)), "topic": t, "n": len(x), "share": point[j], "ci_lo": lo[j], "ci_hi": hi[j]})
    return pd.DataFrame(rows), boots


def add_adj(df, shift, source_col="source"):
    s = df[source_col].map(lambda v: "poster" if v.startswith("poster") else
                           {"reddit": "comment", "reddit_ua": "comment_ua", "reddit_ua_en": "comment_ua_en",
                            "reddit_intl": "comment_intl"}.get(v, "comment"))
    d = np.array([shift.get((src, t), 0.0) for src, t in zip(s, df.topic)])
    df["share_adj"] = expit(logit(df.share.values) + d)
    return df


def logit(p, eps=1e-3):
    p = np.clip(p, eps, 1 - eps)
    return np.log(p / (1 - p))


def expit(x):
    out = 1 / (1 + np.exp(-x))
    return np.where(out < 2e-3, 0.0, out)  # a share of 0 stays 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", type=int, default=1000)
    ap.add_argument("--min-n", type=int, default=20, help="report days/cities with at least this many units")
    ap.add_argument("--out", type=Path, default=DATA / "analysis" / "topics_v1")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)

    units = all_units()
    lab = V.read_llm(DATA / "labels" / "llm_v1" / "all_claude-haiku-5-5" / "labels.jsonl",
                     units.set_index("unit_id").text)

    # posters: every poster with text gets the label of its unique text
    k = pd.read_csv(CLEAN / "kartonky_clean.csv")
    k = k[k.has_text & k.text.notna()]
    first = k.drop_duplicates("text_norm")
    norm2unit = dict(zip(first.text_norm, "P_" + first.id.astype(str)))
    k = k[k.possible_reupload != True].copy()  # noqa: E712
    k["unit_id"] = k.text_norm.map(norm2unit)
    p = k.join(lab, on="unit_id")
    p = p[p.on_topic == "yes"].copy()
    p["cluster"] = p.id.astype(str)
    p["city_grp"] = np.where(p.city_norm.isin(BIG_CITIES), p.city_norm,
                             np.where(p.location_group == "за кордоном", "за кордоном",
                                      np.where(p.location_group == "Україна", "інші міста України", "невідомо")))

    # Reddit: the LLM pool
    pool = comment_pool([])[["id", "subreddit", "link_id", "date_local"]]
    c = pool.assign(unit_id="C_" + pool.id).join(lab, on="unit_id")
    c = c[(c.on_topic == "yes") & c.date_local.between("2026-07-01", "2026-08-31")].copy()
    c["group"] = c.subreddit.map(SUB_GROUP)
    c["cluster"] = c.link_id

    rq2 = pd.read_csv(DATA / "analysis" / "rq2_corrected_all" / "shares.csv", dtype={"class": str})
    rq2["topic"] = rq2.field + "=" + rq2["class"]
    shift = {(r.source, r.topic): logit(np.array(r.corrected)) - logit(np.array(r.llm)) for r in rq2.itertuples()}

    # daily
    pr = p[p.date_reliable == True].assign(source="poster", date=lambda x: x.date_local)  # noqa: E712
    daily = [table(pr, ["source", "date"], args.b, rng)[0]]
    daily.append(table(c.assign(source="reddit", date=c.date_local), ["source", "date"], args.b, rng)[0])
    for g in ["ua", "ua_en", "intl"]:
        x = c[c.group == g]
        daily.append(table(x.assign(source=f"reddit_{g}", date=x.date_local), ["source", "date"], args.b, rng)[0])
    daily = add_adj(pd.concat(daily, ignore_index=True), shift)
    daily.to_csv(args.out / "daily.csv", index=False)

    # periods
    per = []
    x = pr.assign(period=period_of(pr.date_local, POSTER_PERIODS))
    per.append(table(x[x.period != ""], ["source", "period"], args.b, rng)[0])
    x = p.assign(source="poster_upload", period=period_of(p.date_local, POSTER_PERIODS))
    per.append(table(x[x.period != ""], ["source", "period"], args.b, rng)[0])
    x = c.assign(source="reddit", period=period_of(c.date_local, REDDIT_PERIODS))
    per.append(table(x[x.period != ""], ["source", "period"], args.b, rng)[0])
    for g in ["ua", "ua_en", "intl"]:
        x = c[c.group == g].assign(source=f"reddit_{g}")
        x = x.assign(period=period_of(x.date_local, REDDIT_PERIODS))
        per.append(table(x[x.period != ""], ["source", "period"], args.b, rng)[0])
    per = add_adj(pd.concat(per, ignore_index=True), shift)
    per.to_csv(args.out / "periods.csv", index=False)

    # cities, with Kyiv - rest of Ukraine
    cities, boots = table(p.assign(source="poster"), ["source", "city_grp"], args.b, rng, keep_boot=True)
    rest = p[(p.location_group == "Україна") & (p.city_norm != "Київ")]
    r = boot(indicators(rest), rest.cluster.values, args.b, rng)
    kyiv = boots[("poster", "Київ")]
    diff = kyiv - r[3]
    kyiv_point = cities[cities.city_grp == "Київ"].set_index("topic").share.reindex(TOPIC_ID).values
    kd = pd.DataFrame({"source": "poster", "city_grp": "Київ − решта України", "topic": TOPIC_ID,
                       "n": len(rest), "share": kyiv_point - r[0],
                       "ci_lo": np.percentile(diff, 2.5, axis=0), "ci_hi": np.percentile(diff, 97.5, axis=0)})
    cities = add_adj(cities, shift)
    kd["share_adj"] = kd.share  # a difference: the rectifier cancels
    cities = pd.concat([cities, kd], ignore_index=True)
    cities.to_csv(args.out / "cities.csv", index=False)

    # report
    pc = lambda v: "—" if pd.isna(v) else f"{v * 100:.0f}%"  # noqa: E731
    pp = lambda v: "0" if round(v * 100) == 0 else f"{v * 100:+.0f}".replace("-", "−")  # noqa: E731
    cell = lambda r: f"{pc(r.share_adj)} ({pc(r.share)} [{pc(r.ci_lo)}; {pc(r.ci_hi)}])"  # noqa: E731
    L = ["# Динаміка тем: вулиця і Reddit день у день, плакати за містами", "",
         f"Плакати на тему: {len(p):,} (з надійною датою {len(pr):,}); коментарі пулу на тему 01.07–31.08: {len(c):,}. "
         "У клітинках: частка з поправкою (частка LLM [95% ДІ]). Поправка — з RQ2, на шкалі шансів, однакова для всіх днів і міст; ДІ лише для частки LLM.", "",
         "## Періоди", ""]
    srcs = [("poster", "плакати (надійна дата)"), ("poster_upload", "плакати (дата завантаження)"), ("reddit", "Reddit, усі групи"),
            ("reddit_ua", "Reddit ua"), ("reddit_ua_en", "Reddit ua_en"), ("reddit_intl", "Reddit intl")]
    for t in TOPIC_ID:
        L += [f"### {TOPIC_UA[t]}", "", "| джерело | " + " | ".join(n for n, _, _ in REDDIT_PERIODS) + " |",
              "|---|" + "---|" * len(REDDIT_PERIODS)]
        for s, s_ua in srcs:
            x = per[(per.source == s) & (per.topic == t)].set_index("period")
            vals = [cell(x.loc[n]) + f", n={int(x.loc[n].n)}" if n in x.index else "—" for n, _, _ in REDDIT_PERIODS]
            L.append(f"| {s_ua} | " + " | ".join(vals) + " |")
        L.append("")
    L += ["## Плакати за днями (надійна дата, дні з n ≥ %d)" % args.min_n, ""]
    dd = daily[(daily.source == "poster") & (daily.n >= args.min_n)]
    days = sorted(dd.date.unique())
    L += ["| тема | " + " | ".join(d[8:10] + "." + d[5:7] for d in days) + " |", "|---|" + "---|" * len(days)]
    for t in TOPIC_ID:
        x = dd[dd.topic == t].set_index("date")
        L.append(f"| {TOPIC_UA[t]} | " + " | ".join(pc(x.loc[d].share_adj) for d in days) + " |")
    L.append("| n | " + " | ".join(str(int(dd[(dd.date == d)].n.iloc[0])) for d in days) + " |")
    L += ["", "## Reddit за днями 13–24.07 (усі групи)", ""]
    rd = daily[(daily.source == "reddit") & daily.date.between("2026-07-13", "2026-07-24")]
    days = sorted(rd.date.unique())
    L += ["| тема | " + " | ".join(d[8:10] + "." + d[5:7] for d in days) + " |", "|---|" + "---|" * len(days)]
    for t in TOPIC_ID:
        x = rd[rd.topic == t].set_index("date")
        L.append(f"| {TOPIC_UA[t]} | " + " | ".join(pc(x.loc[d].share_adj) for d in days) + " |")
    L.append("| n | " + " | ".join(str(int(rd[(rd.date == d)].n.iloc[0])) for d in days) + " |")
    L += ["", f"## Плакати за містами (усі дати, міста з n ≥ {args.min_n})", ""]
    cs = cities[(cities.n >= args.min_n) | (cities.city_grp == "Київ − решта України")]
    order = [g for g in BIG_CITIES + ["інші міста України", "за кордоном", "невідомо", "Київ − решта України"] if g in set(cs.city_grp)]
    L += ["| тема | " + " | ".join(order) + " |", "|---|" + "---|" * len(order)]
    for t in TOPIC_ID:
        x = cs[cs.topic == t].set_index("city_grp")
        vals = []
        for g in order:
            r_ = x.loc[g]
            vals.append(f"{pp(r_.share)} [{pp(r_.ci_lo)}; {pp(r_.ci_hi)}]" if g.startswith("Київ −") else pc(r_.share_adj))
        L.append(f"| {TOPIC_UA[t]} | " + " | ".join(vals) + " |")
    L.append("| n | " + " | ".join(str(int(cs[cs.city_grp == g].n.iloc[0])) for g in order) + " |")
    L += ["", "Останній стовпець: різниця Київ мінус решта України, в. п., з 95% ДІ (поправка тут скорочується)."]
    (args.out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"saved to {args.out}")
    print(f"posters on topic {len(p):,} (reliable date {len(pr):,}); reddit comments on topic {len(c):,}")


if __name__ == "__main__":
    main()
