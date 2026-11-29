"""
H4 (OCR noise): is the LLM worse on posters whose text came from OCR than on texts typed by users?

kartonky_clean.text_source: user (typed by the uploader), ocr (recognised from the photo), unknown
(not recorded; 78% of posters, and some of these are OCR too).

1. Sample (test posters): per poster, the share of KEY_FIELDS where the LLM matches the reference
   (reference as in llm_errors.py: own annotator, or both annotators where they agree), and the
   same for the two annotators on shared posters. Means by text_source with a 95% bootstrap CI and
   the OCR - user difference. Only ~18 OCR test posters: the CI is wide, read it as a bound.
2. Corpus (all unique poster texts): how often the LLM sets unsure = 1, names OCR or a garbled text
   in its comment, or marks the poster off-topic / unsure on topic; text length in words.
   An indirect measure of how hard a text is to read, with ~225 OCR posters.

Output: data/labels/validation_v1/ocr/{sample.csv,corpus.csv,report.md}
Usage : python scripts/labeling/ocr_check.py [--b 2000]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import validate as V  # noqa: E402
from llm_errors import reference  # noqa: E402
from make_annotation_sample import ANNOTATORS, CLEAN  # noqa: E402

ROOT = V.ROOT
KEY_FIELDS = ["on_topic", "speech_act", "sentiment", "irony", "demand_main", "fedorov_stance",
              "target_fedorov", "target_syrskyi", "target_zelensky"]
SOURCES = ["ocr", "user", "unknown"]
OCR_WORDS = r"ocr|розпізн|спотвор|garbl|нерозбірл|незрозуміл|illegible|typo|опечат"


def match_share(a, b):
    """Per unit: share of KEY_FIELDS where both are labelled and equal (NaN if none comparable)."""
    both = a[KEY_FIELDS].notna() & b[KEY_FIELDS].notna()
    eq = (a[KEY_FIELDS] == b[KEY_FIELDS]) & both
    return eq.sum(1) / both.sum(1).replace(0, np.nan)


def boot_mean(v, b, rng):
    v = v.dropna().values
    if len(v) < 2:
        return np.nan, np.nan, np.nan, None
    draws = rng.choice(v, (b, len(v))).mean(1)
    return v.mean(), *np.percentile(draws, [2.5, 97.5]), draws


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--b", type=int, default=2000)
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--out", type=Path, default=ROOT / "data" / "labels" / "validation_v1" / "ocr")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(2026)

    k = pd.read_csv(CLEAN / "kartonky_clean.csv", dtype={"id": str})
    src = dict(zip(k.id, k.text_source))

    # 1. sample
    key = pd.read_csv(V.ANN / "sample_key.csv", dtype=str)
    key = key[(key.split == "test") & (key.source == "poster")].reset_index(drop=True)
    key["text_source"] = key.orig_id.map(src)
    ann = {a: V.read_annotator(V.ANN / "returned" / f"annotation_{a}.xlsx") for a in ANNOTATORS}
    texts = V.unit_texts()
    llm = V.read_llm(ROOT / "data" / "labels" / "llm_v1" / f"sample_{args.model}" / "labels.jsonl", texts.text)
    ref = reference(key, ann)
    ids = key.unit_id
    s = pd.DataFrame({"unit_id": ids.values, "text_source": key.text_source.values, "role": key.role.values,
                      "llm_vs_ref": match_share(llm.reindex(ids), ref.reindex(ids).reindex(columns=KEY_FIELDS)).values,
                      "human_vs_human": np.where(key.role == "shared",
                                                 match_share(ann[ANNOTATORS[0]].reindex(ids), ann[ANNOTATORS[1]].reindex(ids)).values,
                                                 np.nan),
                      "words": texts.text.reindex(ids).fillna("").str.split().str.len().values})
    s.to_csv(args.out / "sample.csv", index=False)
    rows, dr = [], {}
    for measure in ["llm_vs_ref", "human_vs_human"]:
        for t in SOURCES:
            m, lo, hi, d = boot_mean(s[s.text_source == t][measure], args.b, rng)
            dr[(measure, t)] = d
            rows.append({"measure": measure, "text_source": t, "n": int(s[s.text_source == t][measure].notna().sum()),
                         "mean": m, "ci_lo": lo, "ci_hi": hi})
        for other in ["user", "unknown"]:
            a, b_ = dr[(measure, "ocr")], dr[(measure, other)]
            if a is not None and b_ is not None:
                diff = a - b_
                rows.append({"measure": measure, "text_source": f"ocr - {other}", "n": np.nan,
                             "mean": s[s.text_source == "ocr"][measure].mean() - s[s.text_source == other][measure].mean(),
                             "ci_lo": np.percentile(diff, 2.5), "ci_hi": np.percentile(diff, 97.5)})
    samp = pd.DataFrame(rows)

    # 2. corpus
    recs = {}
    for line in open(ROOT / "data" / "labels" / "llm_v1" / f"all_{args.model}" / "labels.jsonl", encoding="utf-8"):
        r = json.loads(line)
        if r["unit_id"].startswith("P_") and r.get("labels") and not r.get("error"):
            recs[r["unit_id"]] = r["labels"]
    lab = pd.DataFrame.from_dict(recs, orient="index")
    lab["text_source"] = lab.index.str[2:].map(src)
    lab["words"] = lab.index.str[2:].map(dict(zip(k.id, k.text_len_words)))
    lab["unsure_flag"] = lab.get("unsure", 0).fillna(0).astype(float)
    lab["ocr_comment"] = lab.get("comment", "").fillna("").str.contains(OCR_WORDS, case=False, regex=True).astype(float)
    lab["not_on_topic"] = (lab.on_topic != "yes").astype(float)
    corp = []
    for t in SOURCES:
        x = lab[lab.text_source == t]
        row = {"text_source": t, "n": len(x), "median_words": x.words.median()}
        for mcol in ["unsure_flag", "ocr_comment", "not_on_topic"]:
            m, lo, hi, _ = boot_mean(x[mcol], args.b, rng)
            row.update({mcol: m, f"{mcol}_lo": lo, f"{mcol}_hi": hi})
        corp.append(row)
    corp = pd.DataFrame(corp)
    corp.to_csv(args.out / "corpus.csv", index=False)
    samp.to_csv(args.out / "sample_summary.csv", index=False)

    pc = lambda v: "—" if pd.isna(v) else f"{v * 100:.0f}%"  # noqa: E731
    pp = lambda v: "—" if pd.isna(v) else ("0" if round(v * 100) == 0 else f"{v * 100:+.0f}".replace("-", "−"))  # noqa: E731
    src_ua = {"ocr": "OCR", "user": "набрано користувачем", "unknown": "джерело невідоме"}
    L = ["# H4: чи гірше LLM розмічає плакати з OCR-текстом", "",
         "## 1. Ручна вибірка (test-плакати)", "",
         "Частка ключових полів (" + ", ".join(KEY_FIELDS) + "), де мітки збігаються, у середньому на плакат. "
         "Еталон для LLM — анотатор або обидва анотатори, де вони погодились.", "",
         "| джерело тексту | LLM проти еталона | n | люди між собою (спільні) | n |", "|---|---|---|---|---|"]
    for t in SOURCES:
        a = samp[(samp.measure == "llm_vs_ref") & (samp.text_source == t)].iloc[0]
        h = samp[(samp.measure == "human_vs_human") & (samp.text_source == t)].iloc[0]
        L.append(f"| {src_ua[t]} | {pc(a['mean'])} [{pc(a.ci_lo)}; {pc(a.ci_hi)}] | {a.n} | {pc(h['mean'])} [{pc(h.ci_lo)}; {pc(h.ci_hi)}] | {h.n} |")
    for other in ["user", "unknown"]:
        r = samp[(samp.measure == "llm_vs_ref") & (samp.text_source == f"ocr - {other}")]
        if len(r):
            r = r.iloc[0]
            L.append(f"| різниця OCR − {src_ua[other]}, в. п. | {pp(r['mean'])} [{pp(r.ci_lo)}; {pp(r.ci_hi)}] | | | |")
    L += ["", "## 2. Увесь корпус (унікальні тексти плакатів)", "",
          "| джерело тексту | n | медіана слів | LLM ставить unsure | LLM згадує OCR / спотворений текст | не на тему або сумнів щодо теми |",
          "|---|---|---|---|---|---|"]
    for r in corp.itertuples():
        L.append(f"| {src_ua[r.text_source]} | {r.n} | {r.median_words:.0f} | {pc(r.unsure_flag)} [{pc(r.unsure_flag_lo)}; {pc(r.unsure_flag_hi)}] "
                 f"| {pc(r.ocr_comment)} [{pc(r.ocr_comment_lo)}; {pc(r.ocr_comment_hi)}] | {pc(r.not_on_topic)} [{pc(r.not_on_topic_lo)}; {pc(r.not_on_topic_hi)}] |")
    (args.out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"saved to {args.out}")
    print("\n".join(L[6:]))


if __name__ == "__main__":
    main()
