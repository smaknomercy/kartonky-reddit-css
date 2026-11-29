"""
Does xlm-roberta tell the same aggregate story as the LLM? A free check before relabelling H2.

On the Jul-Aug comments that have both an xlm-roberta score and an LLM label (the LLM pool:
Fedorov in the comment body or the thread title), compares the share of negative comments:
  1. unit level   : Cohen's kappa and the confusion table (xlm-roberta vs LLM)
  2. periods      : level per group in 01-14.07, the window 15-20.07, 21-31.07 and August
  3. daily series : correlation of daily shares per group (days with >= 20 comments)
  4. body vs title: negative share of comments naming Fedorov minus comments in Fedorov threads
                    that do not name him (the closest analogue of the H2 gap available here)
  5. people       : the same body - title gap on the 300 annotated comments (stratified by exactly
                    group x body/title), by people (mean of annotators on shared units), the LLM
                    sample run and xlm-roberta on the same units; 95% bootstrap CI for people
Groups weight their subreddits equally, as in h2_did.py. Both measures are uncorrected.
The LLM labels are the reference here only because they agree with people (kappa 0.45, people
0.45 with each other) and xlm-roberta does not (0.14); neither is ground truth.

Output: printed tables + data/sentiment/xlmr_vs_llm/{periods,daily,body_title}.csv
Usage : python scripts/sentiment/xlmr_vs_llm.py
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
import validate as V  # noqa: E402
from make_annotation_sample import ANNOTATORS, SUB_GROUP, comment_pool  # noqa: E402

OUT = ROOT / "data" / "sentiment" / "xlmr_vs_llm"
GROUPS = ["ua", "ua_en", "intl"]
PERIODS = [("01-14.07", "2026-07-01", "2026-07-14"), ("15-20.07", "2026-07-15", "2026-07-20"),
           ("21-31.07", "2026-07-21", "2026-07-31"), ("серпень", "2026-08-01", "2026-08-31")]


def kappa(a, b):
    cats = sorted(set(a) | set(b))
    t = pd.crosstab(a, b).reindex(index=cats, columns=cats, fill_value=0).values
    n = t.sum()
    po, pe = np.trace(t) / n, (t.sum(0) * t.sum(1)).sum() / n ** 2
    return (po - pe) / (1 - pe)


def group_share(d, col):
    """Equal-weight mean over subreddits of the share of negative comments."""
    s = d.groupby("subreddit")[col].mean()
    return s.mean(), int(len(d))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    pool = comment_pool([])[["id", "subreddit", "date_local", "mention"]]
    llm = V.read_llm(ROOT / "data" / "labels" / "llm_v1" / "all_claude-haiku-5-5" / "labels.jsonl")
    llm = llm[llm.index.str.startswith("C_")]
    llm = llm.assign(id=llm.index.str[2:])[["id", "on_topic", "sentiment"]]
    xs = pd.read_csv(ROOT / "data" / "sentiment" / "xlmr_v1" / "scores.csv", dtype={"id": str})
    xs = xs[xs.source == "comment"]
    xs["x_sent"] = xs[list(V.XLMR_MAP)].idxmax(axis=1).map(V.XLMR_MAP)

    d = pool.merge(llm, on="id").merge(xs[["id", "x_sent"]], on="id", how="left")
    print(f"pool {len(pool):,}; with LLM label {len(d):,}; with xlm-roberta too {d.x_sent.notna().sum():,} "
          f"(body {d[d.x_sent.notna()].mention.eq('body').sum():,}, title only {d[d.x_sent.notna()].mention.eq('thread').sum():,})")
    d = d[d.x_sent.notna() & d.sentiment.notna()].copy()  # LLM sentiment is NaN for off-topic units
    d["group"] = d.subreddit.map(SUB_GROUP)
    d["neg_llm"] = (d.sentiment == "negative").astype(float)
    d["neg_x"] = (d.x_sent == "negative").astype(float)
    print(f"compared (LLM on topic): {len(d):,}\n")

    print("1. Unit level")
    print(f"   kappa xlm-roberta vs LLM (3 classes): {kappa(d.x_sent, d.sentiment):.2f}; "
          f"negative vs not: {kappa(d.neg_x, d.neg_llm):.2f}")
    print(pd.crosstab(d.sentiment.rename("LLM"), d.x_sent.rename("xlm-roberta"), normalize="index").round(2).to_string(), "\n")

    rows = []
    for g in GROUPS:
        for name, a, b in PERIODS:
            for mention in ["all", "body", "thread"]:
                x = d[(d.group == g) & d.date_local.between(a, b)]
                if mention != "all":
                    x = x[x.mention == mention]
                if len(x) < 20:
                    continue
                (sl, n), (sx, _) = group_share(x, "neg_llm"), group_share(x, "neg_x")
                rows.append({"group": g, "period": name, "mention": mention, "n": n, "llm": sl, "xlmr": sx})
    per = pd.DataFrame(rows)
    per.to_csv(OUT / "periods.csv", index=False)
    pc = lambda v: f"{v * 100:.0f}%"  # noqa: E731
    print("2. Negative share by period (all pool comments; equal subreddit weights)")
    t = per[per.mention == "all"].assign(llm=lambda x: x.llm.map(pc), xlmr=lambda x: x.xlmr.map(pc))
    print(t.pivot(index="group", columns="period", values=["llm", "xlmr"]).reindex(GROUPS).to_string(), "\n")

    print("3. Daily series: correlation LLM vs xlm-roberta (days with >= 20 comments in the group)")
    daily = []
    for g in GROUPS:
        x = d[d.group == g].groupby("date_local").agg(n=("id", "size"), llm=("neg_llm", "mean"), xlmr=("neg_x", "mean"))
        x = x[x.n >= 20]
        daily.append(x.assign(group=g).reset_index())
        r = x.llm.corr(x.xlmr)
        rs = x.llm.rank().corr(x.xlmr.rank())
        print(f"   {g:6s} days {len(x):3d}  Pearson {r:.2f}  Spearman {rs:.2f}  mean level LLM {pc(x.llm.mean())}, xlm-roberta {pc(x.xlmr.mean())}")
    pd.concat(daily).to_csv(OUT / "daily.csv", index=False)
    print()

    print("4. Body minus title-only (percentage points): does the measure see the same gap?")
    bt = []
    for g in GROUPS:
        for name, _, _ in PERIODS:
            p = per[(per.group == g) & (per.period == name)].set_index("mention")
            if {"body", "thread"} <= set(p.index):
                bt.append({"group": g, "period": name, "n_body": int(p.n["body"]), "n_title": int(p.n["thread"]),
                           "gap_llm": p.llm["body"] - p.llm["thread"], "gap_xlmr": p.xlmr["body"] - p.xlmr["thread"]})
    bt = pd.DataFrame(bt)
    bt.to_csv(OUT / "body_title.csv", index=False)
    print(bt.assign(gap_llm=lambda x: (x.gap_llm * 100).round(1), gap_xlmr=lambda x: (x.gap_xlmr * 100).round(1)).to_string(index=False))
    print()

    print("5. People on the annotation sample: body minus title-only, negative share, pp")
    key = pd.read_csv(V.ANN / "sample_key.csv", dtype=str)
    key = key[key.source == "comment"].set_index("unit_id")
    ann = {a: V.read_annotator(V.ANN / "returned" / f"annotation_{a}.xlsx").reindex(key.index) for a in ANNOTATORS}
    hum = pd.concat([((ann[a].sentiment == "negative").astype(float)
                      .where(ann[a].sentiment.notna() & key.role.isin(["shared", a]))) for a in ANNOTATORS], axis=1).mean(axis=1)
    sl = V.read_llm(ROOT / "data" / "labels" / "llm_v1" / "sample_claude-haiku-5-5" / "labels.jsonl").reindex(key.index)
    xk = xs.set_index("id").x_sent.reindex(key.orig_id).values
    s5 = pd.DataFrame({"group": key.stratum.str.split("/").str[0], "mention": key.stratum.str.split("/").str[1],
                       "human": hum, "llm": (sl.sentiment == "negative").astype(float).where(sl.sentiment.notna()),
                       "xlmr": pd.Series(xk == "negative", index=key.index).astype(float)})
    s5 = s5[s5.human.notna() & s5.llm.notna()]
    rng = np.random.default_rng(2026)
    rows5 = []
    for g in GROUPS:
        b, t = s5[(s5.group == g) & (s5.mention == "body")], s5[(s5.group == g) & (s5.mention == "thread")]
        boot = [rng.choice(b.human.values, len(b)).mean() - rng.choice(t.human.values, len(t)).mean() for _ in range(2000)]
        lo, hi = np.percentile(boot, [2.5, 97.5])
        rows5.append({"group": g, "n_body": len(b), "n_title": len(t),
                      "people": round((b.human.mean() - t.human.mean()) * 100, 1), "people_ci": f"[{lo * 100:+.0f}; {hi * 100:+.0f}]",
                      "llm": round((b.llm.mean() - t.llm.mean()) * 100, 1), "xlmr": round((b.xlmr.mean() - t.xlmr.mean()) * 100, 1),
                      "level_people": f"{b.human.mean():.0%} / {t.human.mean():.0%}", "level_llm": f"{b.llm.mean():.0%} / {t.llm.mean():.0%}",
                      "level_xlmr": f"{b.xlmr.mean():.0%} / {t.xlmr.mean():.0%}"})
    r5 = pd.DataFrame(rows5)
    r5.to_csv(OUT / "people_body_title.csv", index=False)
    print(r5.to_string(index=False))
    print("   levels: negative share body / title-only. Sample units: all 300 comments (dev units included).")
    print(f"\nsaved to {OUT}")


if __name__ == "__main__":
    main()
