"""
Simpson's paradox check for RQ2: does the posters vs comments difference hold inside every subreddit,
and does it depend on how the comments are weighted?

In the corpus the comments come mostly from a few subreddits (r/ukraine, r/worldnews), so a pooled
comment share is a volume-weighted mean. If the posters vs comments gap reversed inside some
subreddits, the pooled gap would mislead. For each topic (topic_dynamics.TOPICS):
  - the comment share per subreddit, with a 95% thread bootstrap CI;
  - the comment share three ways: pooled (by volume), equal weights of the 8 subreddits, equal
    weights of the 3 groups;
  - the poster share, and whether every subreddit lies on the same side of it.
Shares are LLM shares among on-topic units and, as in topic_dynamics.py, moved by the RQ2 correction
on the log-odds scale (share_adj). Uncertainty of the correction is not included.

Output: data/analysis/rq2_simpson/{subreddits.csv,weights.csv,report.md}
Usage : python scripts/analysis/rq2_simpson.py [--b 1000]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
import topic_dynamics as T  # noqa: E402
import validate as V  # noqa: E402
from llm_label import all_units  # noqa: E402
from make_annotation_sample import SUB_GROUP, comment_pool  # noqa: E402

SUBS = list(SUB_GROUP)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", type=int, default=1000)
    ap.add_argument("--out", type=Path, default=T.DATA / "analysis" / "rq2_simpson")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)

    units = all_units()
    lab = V.read_llm(T.DATA / "labels" / "llm_v1" / "all_claude-haiku-5-5" / "labels.jsonl",
                     units.set_index("unit_id").text)
    lab = lab[lab.on_topic == "yes"]
    posters = lab[lab.index.str.startswith("P_")]
    pool = comment_pool([])[["id", "subreddit", "link_id"]]
    c = pool.assign(unit_id="C_" + pool.id).join(lab, on="unit_id", how="inner")
    c["group"] = c.subreddit.map(SUB_GROUP)

    rq2 = pd.read_csv(T.DATA / "analysis" / "rq2_corrected_all" / "shares.csv", dtype={"class": str})
    rq2["topic"] = rq2.field + "=" + rq2["class"]
    shift = {(r.source, r.topic): T.logit(np.array(r.corrected)) - T.logit(np.array(r.llm)) for r in rq2.itertuples()}
    adj = lambda share, src, t: float(T.expit(T.logit(np.array(share)) + shift.get((src, t), 0.0)))  # noqa: E731

    Xp = T.indicators(posters)
    p_share = Xp.mean(0)
    rows = []
    for s in SUBS:
        x = c[c.subreddit == s]
        point, lo, hi, _ = T.boot(T.indicators(x), x.link_id.values, args.b, rng)
        for j, t in enumerate(T.TOPIC_ID):
            rows.append({"subreddit": s, "group": SUB_GROUP[s], "topic": t, "n": len(x), "share": point[j],
                         "ci_lo": lo[j], "ci_hi": hi[j], "share_adj": adj(point[j], "comment", t)})
    sub = pd.DataFrame(rows)
    sub.to_csv(args.out / "subreddits.csv", index=False)

    Xc = T.indicators(c)
    w_rows = []
    for j, t in enumerate(T.TOPIC_ID):
        st = sub[sub.topic == t].set_index("subreddit")
        pooled = Xc[:, j].mean()
        eq_sub = st.share.mean()
        eq_grp = st.groupby("group").share.apply(lambda v: np.average(v, weights=st.loc[v.index, "n"])).mean()
        p = p_share[j]
        side = np.sign(st.share - p)
        same = (side == np.sign(pooled - p)).all()
        ci_side = ((st.ci_hi < p) | (st.ci_lo > p))
        w_rows.append({"topic": t, "poster": p, "pooled": pooled, "equal_subreddits": eq_sub, "equal_groups": eq_grp,
                       "poster_adj": adj(p, "poster", t), "pooled_adj": adj(pooled, "comment", t),
                       "equal_subreddits_adj": adj(eq_sub, "comment", t), "equal_groups_adj": adj(eq_grp, "comment", t),
                       "all_subreddits_same_side": bool(same), "subreddits_ci_excluding_poster": int(ci_side.sum()),
                       "min_sub": st.share.min(), "max_sub": st.share.max()})
    w = pd.DataFrame(w_rows)
    w.to_csv(args.out / "weights.csv", index=False)

    pc = lambda v: f"{v * 100:.0f}%"  # noqa: E731
    L = ["# RQ2: перевірка на парадокс Сімпсона", "",
         f"Плакатів на тему {len(posters):,}, коментарів на тему {len(c):,}. Частки з поправкою RQ2 (шкала шансів); "
         "у дужках діапазон часток LLM по 8 сабредітах.", "",
         "| тема | плакати | коментарі: за обсягом | рівні ваги сабредітів | рівні ваги груп | усі 8 сабредітів по один бік від плакатів | з них ДІ не перетинає частку плакатів |",
         "|---|---|---|---|---|---|---|"]
    for r in w.itertuples():
        L.append(f"| {T.TOPIC_UA[r.topic]} | {pc(r.poster_adj)} | {pc(r.pooled_adj)} | {pc(r.equal_subreddits_adj)} "
                 f"| {pc(r.equal_groups_adj)} | {'так' if r.all_subreddits_same_side else 'ні'} ({pc(r.min_sub)}–{pc(r.max_sub)}) "
                 f"| {r.subreddits_ci_excluding_poster} з 8 |")
    L += ["", "## Частки LLM по сабредітах", "", "| тема | плакати | " + " | ".join(f"r/{s}" for s in SUBS) + " |",
          "|---|---|" + "---|" * len(SUBS)]
    for j, t in enumerate(T.TOPIC_ID):
        st = sub[sub.topic == t].set_index("subreddit")
        L.append(f"| {T.TOPIC_UA[t]} | {pc(p_share[j])} | " + " | ".join(pc(st.share[s]) for s in SUBS) + " |")
    L.append("| n | " + f"{len(posters):,} | " + " | ".join(f"{int(sub[sub.subreddit == s].n.iloc[0]):,}" for s in SUBS) + " |")
    (args.out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"saved to {args.out}")
    print(w[["topic", "poster", "pooled", "equal_subreddits", "equal_groups", "all_subreddits_same_side",
             "subreddits_ci_excluding_poster"]].to_string(index=False, float_format=lambda v: f"{v:.2f}"))


if __name__ == "__main__":
    main()
