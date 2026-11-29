"""
Typical LLM errors on the manual annotation sample (HW4, requirement 5b).

Compares the LLM labels (sample run of the latest prompt, with the Fedorov name rule) with the
people on the test units. Reference label: the annotator's label on own units; on shared units
only where both annotators agree (a disagreement between people is not an LLM error). Fields of
off-topic units are not compared (as in validate.py); on_topic itself is.

An error pattern is (source, field, human label -> LLM label). Comments are split by where
Fedorov appears: in the comment body or only in the thread title, since the LLM sees the title.

Output: data/labels/validation_v1/errors/
  errors.csv     one row per unit x field where the LLM differs: text, context, LLM unsure/comment
  patterns.csv   source, mention, field, human, llm, n, n_weighted, share_of_field (n / compared units)
  report.md      top patterns with up to 3 examples each (Ukrainian headings; texts as they are)

Usage: python scripts/labeling/llm_errors.py [--model claude-haiku-5-5] [--top 15] [--min-n 3]
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate as V  # noqa: E402
from make_annotation_sample import ANNOTATORS  # noqa: E402

ROOT = V.ROOT
FIELDS = [f for f in V.FIELDS if f != "demand_second"]  # demand_second is too rare to show
MAX_TEXT = 220


def reference(key, ann):
    """unit x field: annotator label on own units, agreed label on shared units, NaN otherwise."""
    ref = pd.DataFrame(index=key.unit_id, columns=FIELDS, dtype=object)
    a1, a2 = (ann[a] for a in ANNOTATORS)
    for a in ANNOTATORS:
        own = key[key.role == a].unit_id
        ref.loc[own, FIELDS] = ann[a].reindex(own)[FIELDS].values
    shared = key[key.role == "shared"].unit_id
    v1, v2 = a1.reindex(shared)[FIELDS], a2.reindex(shared)[FIELDS]
    agree = (v1 == v2) | (v1.isna() & v2.isna())
    ref.loc[shared, FIELDS] = v1.where(agree).values
    return ref


def short(t):
    t = " ".join(str(t).split())
    return t if len(t) <= MAX_TEXT else t[:MAX_TEXT - 1] + "…"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--min-n", type=int, default=3)
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "labels" / "validation_v1" / "errors")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    key = pd.read_csv(V.ANN / "sample_key.csv", dtype=str)
    key = key[key.split == "test"].reset_index(drop=True)
    w = V.stratum_weights(pd.read_csv(V.ANN / "sample_key.csv", dtype=str))
    texts = V.unit_texts()
    ann = {a: V.read_annotator(V.ANN / "returned" / f"annotation_{a}.xlsx") for a in ANNOTATORS}
    llm = V.read_llm(ROOT / "data" / "labels" / "llm_v1" / f"sample_{args.model}" / "labels.jsonl", texts.text)
    ref = reference(key, ann)

    meta = key.set_index("unit_id")
    where = np.where(meta.source == "poster", "poster", meta.stratum.str.split("/").str[1])
    meta = meta.assign(mention=where)

    rows, compared = [], []
    for f in FIELDS:
        h, m = ref[f], llm[f].reindex(ref.index)
        ok = h.notna() & m.notna()
        for u in ref.index[ok]:
            compared.append({"unit_id": u, "field": f})
            if h[u] != m[u]:
                rows.append({"unit_id": u, "source": meta.source[u], "mention": meta.mention[u],
                             "role": meta.role[u], "field": f, "human": h[u], "llm": m[u],
                             "llm_unsure": llm.unsure.get(u, np.nan) if "unsure" in llm else np.nan,
                             "llm_comment": llm.comment.get(u, "") if "comment" in llm else "",
                             "text": texts.text.get(u, ""), "context": texts.context.get(u, "")})
    err = pd.DataFrame(rows)
    comp = pd.DataFrame(compared).merge(meta[["source", "mention"]], left_on="unit_id", right_index=True)
    n_comp = comp.groupby(["source", "mention", "field"]).size().rename("n_compared")
    err["weight"] = err.unit_id.map(w).where(err.source == "comment", 1.0)
    err.to_csv(args.out / "errors.csv", index=False)

    pat = (err.groupby(["source", "mention", "field", "human", "llm"])
           .agg(n=("unit_id", "size"), n_weighted=("weight", "sum")).reset_index())
    pat = pat.join(n_comp, on=["source", "mention", "field"])
    pat["share_of_field"] = pat.n / pat.n_compared
    pat = pat.sort_values(["n", "share_of_field"], ascending=False)
    pat.to_csv(args.out / "patterns.csv", index=False)

    where_ua = {"poster": "плакати", "body": "коментарі, Федоров у тексті", "thread": "коментарі, Федоров лише в заголовку треду"}
    L = ["# Типові помилки LLM на ручній вибірці", "",
         f"Модель: {args.model}, test-одиниці ({len(key)}). Еталон: мітка анотатора; на спільних одиницях лише там, "
         "де обидва анотатори погодились. Патерн = поле, мітка людей → мітка LLM. "
         f"Частка — від порівняних одиниць цього поля в цій групі. Показано патерни з n ≥ {args.min_n}.", "",
         "## Огляд", "", "| група | поле | люди → LLM | n | частка |", "|---|---|---|---|---|"]
    top = pat[pat.n >= args.min_n].head(args.top)
    for r in top.itertuples():
        L.append(f"| {where_ua[r.mention]} | {r.field} | {r.human} → {r.llm} | {r.n} | {r.share_of_field:.0%} |")
    L.append("")
    rng = np.random.default_rng(2026)
    for r in top.itertuples():
        L += [f"## {r.field}: {r.human} → {r.llm} ({where_ua[r.mention]}, {r.n} з {r.n_compared})", ""]
        ex = err[(err.source == r.source) & (err.mention == r.mention) & (err.field == r.field)
                 & (err.human == r.human) & (err.llm == r.llm)].copy()
        ex["shared"] = ex.role == "shared"
        ex["len"] = ex.text.str.len()
        ex["rnd"] = rng.random(len(ex))
        for e in ex.sort_values(["shared", "len", "rnd"], ascending=[False, True, True]).head(3).itertuples():
            note = " (обидва анотатори)" if e.shared else ""
            L.append(f"- `{e.unit_id}`{note}: «{short(e.text)}»")
            if r.source == "comment":
                L.append(f"  контекст: {short(e.context)}")
            if e.llm_unsure == "1" or e.llm_unsure == 1 or str(e.llm_comment).strip():
                L.append(f"  LLM: unsure = {e.llm_unsure}; {short(e.llm_comment)}")
        L.append("")
    (args.out / "report.md").write_text("\n".join(L), encoding="utf-8")
    print(f"saved to {args.out}: {len(err)} unit-field errors, {len(pat)} patterns")
    print(top[["mention", "field", "human", "llm", "n", "n_compared", "share_of_field"]]
          .to_string(index=False, float_format=lambda v: f"{v:.2f}"))


if __name__ == "__main__":
    main()
