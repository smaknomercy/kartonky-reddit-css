"""
Event study: Reddit's attention to Fedorov after his appointment (14.01.2026) and his dismissal
(15.07.2026), on one scale (HW4, "what next" item turned into an analysis).

Measure: comments mentioning Fedorov (FEDOROV regex in the body, as everywhere in the project) per
10,000 comments of our 8 subreddits; AutoModerator and removed texts excluded. All groups pooled and
by group (ua, ua_en, intl). Attention only: there are no LLM labels for January, and the xlm-roberta
tone failed validation (scripts/sentiment/xlmr_vs_llm.py).

Event time
  Days: day 0 = 14.01 (parliament vote) and 15.07 (dismissal, reported in the evening), Kyiv dates.
  Hours: hours since the first thread on the decision in our subreddits (--t0-app, --t0-dis).
Pre-event level: days -13..-4 of each event (before the rumours), mean and sd of the daily rate.
Summary per event and group
  peak rate and day; peak / pre-event level; excess attention = sum over days 0..30 of
  (rate - pre-event mean), in "mentions per 10k comments x days"; half-life = first day after the peak
  with rate <= pre + (peak - pre) / 2; back to baseline = first day after the peak starting 3 days in a
  row with rate <= pre mean + 2 sd (NaN if not within the window).
Namesakes: share of Fedorov comments that also mention Zaporizhzhia or Ivan (the regional governor
Ivan Fedorov), per event window, as a noise estimate.

Input : data/clean_janfeb/reddit_comments.csv, data/clean/reddit_comments.csv
Output: data/analysis/event_study/{daily.csv,hourly.csv,summary.csv,report.md}
Usage : python scripts/reddit/event_study.py [--days-after 45]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
from make_annotation_sample import FEDOROV, SUB_GROUP  # noqa: E402

DATA = ROOT / "data"
NAMESAKE = r"запоріж|запорож|zaporiz|zaporozh|іван|иван|ivan"
GROUPS = ["all", "ua", "ua_en", "intl"]
GROUP_UA = {"all": "усі групи", "ua": "ua", "ua_en": "ua_en", "intl": "intl"}


def read_counts(path, t0_hour):
    """Daily and hourly counts per subreddit: all comments, Fedorov comments, namesake hits."""
    cols = ["subreddit", "body", "datetime_local", "date_local", "text_removed", "is_automod"]
    day, hour = [], []
    t0 = pd.Timestamp(t0_hour)
    for ch in pd.read_csv(path, usecols=cols, dtype=str, keep_default_na=False, chunksize=300_000):
        ch = ch[(ch.text_removed != "True") & (ch.is_automod != "True")]
        fed = ch.body.str.contains(FEDOROV, case=False, regex=True)
        ch = ch.assign(fed=fed.astype(int),
                       namesake=(fed & ch.body.str.contains(NAMESAKE, case=False, regex=True)).astype(int))
        day.append(ch.groupby(["date_local", "subreddit"]).agg(n=("fed", "size"), fed=("fed", "sum"),
                                                              namesake=("namesake", "sum")).reset_index())
        h = (pd.to_datetime(ch.datetime_local) - t0).dt.total_seconds() // 3600
        x = ch.assign(hour=h)
        x = x[x.hour.between(-48, 168)]
        hour.append(x.groupby(["hour", "subreddit"]).agg(n=("fed", "size"), fed=("fed", "sum")).reset_index())
    day = pd.concat(day).groupby(["date_local", "subreddit"], as_index=False).sum()
    hour = pd.concat(hour).groupby(["hour", "subreddit"], as_index=False).sum()
    return day, hour


def by_group(df, key):
    df = df.assign(group=df.subreddit.map(SUB_GROUP))
    out = [df.groupby(key, as_index=False)[["n", "fed"]].sum().assign(group="all")]
    out.append(df.groupby([key, "group"], as_index=False)[["n", "fed"]].sum())
    out = pd.concat(out, ignore_index=True)
    out["rate"] = out.fed / out.n * 1e4
    return out


def summarize(d, pre=(-13, -4), post=30):
    pre_d = d[d.day.between(*pre)]
    m, s = pre_d.rate.mean(), pre_d.rate.std()
    after = d[d.day >= 0].sort_values("day")
    pk = after.loc[after.rate.idxmax()]
    rest = after[after.day > pk.day]
    half = rest[rest.rate <= m + (pk.rate - m) / 2].day.min()
    low = (rest.rate <= m + 2 * s).values
    back = np.nan
    for i in range(len(low) - 2):
        if low[i:i + 3].all():
            back = rest.day.values[i]
            break
    exc = (d[d.day.between(0, post)].rate - m).sum()
    # 95% CI of the peak rate (Poisson on the count)
    lo, hi = [max(pk.fed + z * np.sqrt(pk.fed), 0) / pk.n * 1e4 for z in (-1.96, 1.96)]
    return {"pre_mean": m, "pre_sd": s, "peak_day": int(pk.day), "peak_rate": pk.rate, "peak_lo": lo, "peak_hi": hi,
            "peak_n": int(pk.n), "peak_fed": int(pk.fed), "peak_ratio": pk.rate / m if m > 0 else np.nan,
            "excess_0_30": exc, "half_life_day": half, "back_to_baseline_day": back}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t0-app", default="2026-01-14 12:32", help="first thread on the appointment (Kyiv)")
    ap.add_argument("--t0-dis", default="2026-07-15 20:15", help="first thread on the dismissal decision (Kyiv)")
    ap.add_argument("--days-after", type=int, default=45)
    ap.add_argument("--out", type=Path, default=DATA / "analysis" / "event_study")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    events = {"appointment": ("2026-01-14", args.t0_app, DATA / "clean_janfeb" / "reddit_comments.csv"),
              "dismissal": ("2026-07-15", args.t0_dis, DATA / "clean" / "reddit_comments.csv")}
    daily, hourly, summ, noise = [], [], [], {}
    for ev, (d0, t0, path) in events.items():
        print(f"reading {path.name} for {ev} ...", flush=True)
        day, hour = read_counts(path, t0)
        dd = by_group(day, "date_local")
        dd["day"] = (pd.to_datetime(dd.date_local) - pd.Timestamp(d0)).dt.days
        dd = dd[dd.day.between(-13, args.days_after)].assign(event=ev)
        daily.append(dd)
        hh = by_group(hour, "hour").assign(event=ev)
        hourly.append(hh)
        w = day.assign(dd=(pd.to_datetime(day.date_local) - pd.Timestamp(d0)).dt.days)
        w = w[w.dd.between(0, 30)]
        noise[ev] = (int(w.namesake.sum()), int(w.fed.sum()))
        for g in GROUPS:
            summ.append({"event": ev, "group": g, **summarize(dd[dd.group == g])})
    daily, hourly, summ = pd.concat(daily), pd.concat(hourly), pd.DataFrame(summ)
    daily.to_csv(args.out / "daily.csv", index=False)
    hourly.to_csv(args.out / "hourly.csv", index=False)
    summ.to_csv(args.out / "summary.csv", index=False)

    f1 = lambda v: "—" if pd.isna(v) else f"{v:.1f}".replace(".", ",")  # noqa: E731
    f0 = lambda v: "—" if pd.isna(v) else f"{v:.0f}"  # noqa: E731
    ev_ua = {"appointment": "призначення (14.01)", "dismissal": "звільнення (15.07)"}
    L = ["# Event study: увага Reddit до Федорова після призначення і після звільнення", "",
         "Згадки Федорова на 10 тис. коментарів 8 сабредітів. День 0: 14.01 і 15.07. "
         "Фон: дні −13…−4 кожної події. Надлишкова увага: сума (частка − фон) за дні 0…30.", "",
         "| подія | група | фон | пік (день) | пік, разів до фону | надлишкова увага, 0–30 | напівперіод, день | повернення до фону, день |",
         "|---|---|---|---|---|---|---|---|"]
    for r in summ.itertuples():
        L.append(f"| {ev_ua[r.event]} | {GROUP_UA[r.group]} | {f1(r.pre_mean)} | {f0(r.peak_rate)} [{f0(r.peak_lo)}; {f0(r.peak_hi)}] "
                 f"(день {r.peak_day}) | {f1(r.peak_ratio)} | {f0(r.excess_0_30)} | {f0(r.half_life_day)} | {f0(r.back_to_baseline_day)} |")
    L += ["", "## Перші 7 днів (усі групи), згадок на 10 тис. коментарів", "",
          "| подія | " + " | ".join(f"день {i}" for i in range(-3, 8)) + " |", "|---|" + "---|" * 11]
    for ev in events:
        x = daily[(daily.event == ev) & (daily.group == "all")].set_index("day").rate
        L.append(f"| {ev_ua[ev]} | " + " | ".join(f1(x.get(i, np.nan)) for i in range(-3, 8)) + " |")
    L += ["", "## Однофамільці", ""]
    for ev, (a, b) in noise.items():
        L.append(f"- {ev_ua[ev]}: {a} з {b} згадок за дні 0–30 ({a / max(b, 1):.1%}) також містять «Запоріжжя» або «Іван».")
    (args.out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"saved to {args.out}")
    print(summ[["event", "group", "pre_mean", "peak_day", "peak_rate", "peak_ratio", "excess_0_30",
                "half_life_day", "back_to_baseline_day"]].to_string(index=False, float_format=lambda v: f"{v:.1f}"))


if __name__ == "__main__":
    main()
