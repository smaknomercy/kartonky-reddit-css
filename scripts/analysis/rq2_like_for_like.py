"""
Like-for-like check for the main RQ2 contrast ("posters demand, Reddit discusses").

Posters are written by protesters, who almost all support Fedorov; most Reddit commenters are outside
observers. So the poster vs comment gap could be a gap between participants and onlookers, not between
street and network. Here the comparison is repeated on matched subsets:
  - comments that support Fedorov (fedorov_stance = support), the closest online analogue of protesters;
  - comments in the Ukrainian communities (group ua);
  - both at once;
  - and, on the poster side, posters that support Fedorov.
For each subset: LLM shares among on-topic units with a 95% thread (comments) / poster (posters)
bootstrap CI, and the share moved by the RQ2 correction on the log-odds scale (share_adj), as in
rq2_simpson.py. The correction is estimated on all comments / all posters, so for subsets it is an
approximation; its uncertainty is not included.

Output: data/analysis/rq2_like_for_like/{shares.csv,report.md}
Usage : python scripts/analysis/rq2_like_for_like.py [--b 1000]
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

KEEP = ["has_demand=1", "speech_act=demand", "speech_act=rally", "speech_act=outrage", "speech_act=discussion"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", type=int, default=1000)
    ap.add_argument("--out", type=Path, default=T.DATA / "analysis" / "rq2_like_for_like")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)

    units = all_units()
    lab = V.read_llm(T.DATA / "labels" / "llm_v1" / "all_claude-haiku-5-5" / "labels.jsonl",
                     units.set_index("unit_id").text)
    lab = lab[lab.on_topic == "yes"]
    posters = lab[lab.index.str.startswith("P_")].copy()
    posters["cluster"] = posters.index
    pool = comment_pool([])[["id", "subreddit", "link_id"]]
    c = pool.assign(unit_id="C_" + pool.id).join(lab, on="unit_id", how="inner")
    c["group"] = c.subreddit.map(SUB_GROUP)
    c["cluster"] = c.link_id

    rq2 = pd.read_csv(T.DATA / "analysis" / "rq2_corrected_all" / "shares.csv", dtype={"class": str})
    rq2["topic"] = rq2.field + "=" + rq2["class"]
    shift = {(r.source, r.topic): T.logit(np.array(r.corrected)) - T.logit(np.array(r.llm)) for r in rq2.itertuples()}
    adj = lambda share, src, t: float(T.expit(T.logit(np.array(share)) + shift.get((src, t), 0.0)))  # noqa: E731

    subsets = [
        ("poster", "усі плакати", posters),
        ("poster", "плакати на підтримку Федорова", posters[posters.fedorov_stance == "support"]),
        ("comment", "усі коментарі", c),
        ("comment", "коментарі на підтримку Федорова", c[c.fedorov_stance == "support"]),
        ("comment", "коментарі українських спільнот", c[c.group == "ua"]),
        ("comment", "українські спільноти, на підтримку Федорова", c[(c.group == "ua") & (c.fedorov_stance == "support")]),
    ]
    rows = []
    for src, name, x in subsets:
        r = T.boot(T.indicators(x), x.cluster.values, args.b, rng)
        point, lo, hi = r[:3]
        for j, t in enumerate(T.TOPIC_ID):
            if t not in KEEP:
                continue
            rows.append({"source": src, "subset": name, "topic": t, "n": len(x), "share": point[j],
                         "ci_lo": lo[j], "ci_hi": hi[j], "share_adj": adj(point[j], src, t)})
    d = pd.DataFrame(rows)
    d.to_csv(args.out / "shares.csv", index=False)

    pc = lambda v: f"{v * 100:.0f}%"  # noqa: E731
    L = ["# RQ2: порівняння подібного з подібним", "",
         "Частки LLM серед текстів на тему, 95% ДІ (бутстреп за тредами / плакатами), у дужках частка з поправкою RQ2 "
         "(шкала шансів; поправку оцінено на всіх текстах джерела, для підмножин це наближення).", "",
         "| підмножина | n | " + " | ".join(T.TOPIC_UA[t] for t in KEEP) + " |", "|---|---|" + "---|" * len(KEEP)]
    for name, g in d.groupby("subset", sort=False):
        g = g.set_index("topic")
        L.append(f"| {name} | {int(g.n.iloc[0]):,} | " + " | ".join(
            f"{pc(g.share[t])} [{pc(g.ci_lo[t])}; {pc(g.ci_hi[t])}] ({pc(g.share_adj[t])})" for t in KEEP) + " |")
    (args.out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"saved to {args.out}")
    print("\n".join(L[4:]))


if __name__ == "__main__":
    main()
