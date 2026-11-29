"""
RQ2 shares corrected for LLM errors with the manual annotation (prediction-powered inference).

For every label class the LLM share on the whole corpus is corrected by the mean difference
between people and the LLM on the manually annotated test units of the same source:

    corrected = mean_corpus(LLM) + mean_sample(human - LLM)

(Angelopoulos et al. 2023, "Prediction-powered inference"; Egami et al. 2023, DSL). The estimate
is unbiased whatever the LLM's errors, as long as the annotated units are a random sample of the
corpus; the CI widens with the size of the errors and shrinks with the size of the sample.
Shares are among on-topic units, so the on-topic share is corrected the same way and the
corrected share is a ratio: (corrected P(on topic and class)) / (corrected P(on topic)).

Sample
  Test units of annotation_v1 only (split=test; dev units were used to tune the prompt).
  Posters are a simple random sample. Comments are stratified (group x body/thread), weighted by
  stratum size / test units in the stratum. Human label: on shared units the mean of the two
  annotators (a soft label: 0.5 where they disagree), so no adjudication is needed. Where a
  person left a field blank on an on-topic unit, the unit gets no correction for that field.
  LLM labels of the sample: the sample run of the same model and prompt (llm_v1/sample_<model>),
  with the Fedorov name rule, like the corpus.
CI
  95% percentile bootstrap, B draws of both parts at once: the corpus by threads/posters within
  strata (as in rq2_compare.py), the sample by units within strata. Shares are clipped to [0, 1].
kappa_people
  Cohen's kappa between the two annotators on the shared units (validation_v1/metrics.csv):
  where it is low the "truth" itself is uncertain, and the correction cannot fix that.

Output: data/analysis/rq2_corrected_<scope>/
  shares.csv   field, class, source, llm, corrected, ci_lo, ci_hi, n_corpus, n_test, kappa_people
  diffs.csv    field, class, contrast, llm, corrected, ci_lo, ci_hi
  report.md    LLM vs corrected shares, posters vs comments (Ukrainian)

Usage: python scripts/analysis/rq2_corrected.py [--model claude-haiku-5-5] [--b 2000]
"""
import argparse
import re
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts" / "analysis"))
sys.path.insert(0, str(ROOT / "scripts" / "labeling"))
import rq2_compare as R  # noqa: E402
import validate as V  # noqa: E402
from make_annotation_sample import ANNOTATORS  # noqa: E402

COLS = [(f, c) for f in R.CATEGORICAL for c in R.CLASSES[f]] + [(f, "1") for f in R.BINARY]
SOURCES = ["poster", "comment", "comment_ua", "comment_ua_en", "comment_intl"]
CONTRASTS = [("poster", "comment"), ("poster", "comment_ua"), ("comment_ua", "comment_intl")]


def indicators(df):
    """(units, 1 + len(COLS)). Column 0: on_topic == yes. Then 1[on topic and field == class].
    NaN where on_topic is missing, or the field is missing on an on-topic unit."""
    on = (df.on_topic == "yes").values
    miss_on = df.on_topic.isna().values
    out = [np.where(miss_on, np.nan, on.astype(float))]
    for f, c in COLS:
        v = df[f]
        z = np.where(on, (v == c).values.astype(float), 0.0)
        out.append(np.where(miss_on | (on & v.isna().values), np.nan, z))
    return np.column_stack(out)


def sample_part(model):
    """Test units: Y - f per unit, weights, strata, source masks."""
    key = pd.read_csv(V.ANN / "sample_key.csv", dtype=str)
    key = key[key.split == "test"].reset_index(drop=True)
    texts = V.unit_texts()
    llm = V.read_llm(ROOT / "data" / "labels" / "llm_v1" / f"sample_{model}" / "labels.jsonl", texts.text)
    f = indicators(llm.reindex(key.unit_id))
    if np.isnan(f[:, 0]).any():
        sys.exit(f"LLM labels missing for {np.isnan(f[:, 0]).sum()} test units")
    ys = []
    for a in ANNOTATORS:
        y = indicators(V.read_annotator(V.ANN / "returned" / f"annotation_{a}.xlsx").reindex(key.unit_id))
        y[~key.role.isin(["shared", a]).values] = np.nan
        ys.append(y)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN slices: units without a person
        y = np.nanmean(np.stack(ys), axis=0)
    no_human = np.isnan(y[:, 0])
    blank = np.isnan(y) & ~no_human[:, None]
    y = np.where(np.isnan(y), f, y)  # no human label -> no correction
    f = np.nan_to_num(f)
    keep = ~no_human
    key, delta = key[keep].reset_index(drop=True), (y - f)[keep]

    log = (V.ANN / "sampling_log.txt").read_text(encoding="utf-8")
    sizes = re.findall(r"(\w+/\w+) ([\d,]+)", log.split("stratum sizes:")[1].split("\n")[0])
    sizes = {k: int(v.replace(",", "")) for k, v in sizes}
    n_test = key.groupby("stratum").size()
    w = key.stratum.map(lambda s: sizes[s] / n_test[s] if s in sizes else 1.0).values
    masks = {"poster": (key.source == "poster").values, "comment": (key.source == "comment").values,
             "comment_ua": key.stratum.str.startswith("ua/").values,
             "comment_ua_en": key.stratum.str.startswith("ua_en/").values,
             "comment_intl": key.stratum.str.startswith("intl/").values}
    info = {"no_human": int(no_human.sum()), "blank_fields": int(blank[keep][:, 1:].sum())}
    return key, delta, w, masks, info


def mean_by(Wt, M, masks):
    """Wt: (k, units) weights; M: (units, cols) -> {source: (k, cols)} weighted means."""
    return {s: (Wt[:, m] @ M[m]) / np.maximum(Wt[:, m].sum(1), 1e-12)[:, None] for s, m in masks.items()}


def sample_boot(key, w, b, rng, chunk):
    groups = [np.flatnonzero((key.stratum == s).values) for s in key.stratum.unique()]
    for start in range(0, b, chunk):
        k = min(chunk, b - start)
        m = np.zeros((k, len(key)))
        for idx in groups:
            m[:, idx] = rng.multinomial(len(idx), np.full(len(idx), 1 / len(idx)), size=k)
        yield m * w


def ratio(x):
    return np.clip(x[..., 1:] / np.maximum(x[..., [0]], 1e-12), 0, 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="claude-haiku-5-5")
    ap.add_argument("--b", type=int, default=2000)
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    out = args.out or R.DATA / "analysis" / "rq2_corrected_all"
    out.mkdir(parents=True, exist_ok=True)

    d = R.load_units("all", R.DATA / "labels" / "llm_v1" / f"all_{args.model}" / "labels.jsonl")
    F = np.nan_to_num(indicators(d))
    cmask = R.source_masks(d)
    key, delta, w, smask, info = sample_part(args.model)

    full = mean_by(d.weight.values[None, :], F, cmask)
    rect = mean_by(w[None, :], delta, smask)
    llm = {s: ratio(full[s])[0] for s in SOURCES}
    corr = {s: ratio(full[s] + rect[s])[0] for s in SOURCES}

    rng = np.random.default_rng(2026)
    boot = {s: [] for s in SOURCES}
    chunk = 250
    for wb, ws in zip(R.bootstrap_weights(d, args.b, rng, chunk), sample_boot(key, w, args.b, rng, chunk)):
        fb, rb = mean_by(wb, F, cmask), mean_by(ws, delta, smask)
        for s in SOURCES:
            boot[s].append(ratio(fb[s] + rb[s]))
    boot = {s: np.vstack(v) for s, v in boot.items()}

    met = pd.read_csv(ROOT / "data" / "labels" / "validation_v1" / "metrics.csv")
    met = met[(met.comparison == "human_human") & (met.weighting == "unweighted")]
    kap = {(r.source, r.field): r.kappa for r in met.itertuples()}

    rows, diffs = [], []
    for j, (f, c) in enumerate(COLS):
        for s in SOURCES:
            lo, hi = np.percentile(boot[s][:, j], [2.5, 97.5])
            src = "poster" if s == "poster" else "comment"
            rows.append({"field": f, "class": c, "source": s, "llm": llm[s][j], "corrected": corr[s][j],
                         "ci_lo": lo, "ci_hi": hi, "n_corpus": int(cmask[s].sum()), "n_test": int(smask[s].sum()),
                         "kappa_people": kap.get((src, f), np.nan)})
        for a, bb in CONTRASTS:
            lo, hi = np.percentile(boot[a][:, j] - boot[bb][:, j], [2.5, 97.5])
            diffs.append({"field": f, "class": c, "contrast": f"{a} - {bb}", "llm": llm[a][j] - llm[bb][j],
                          "corrected": corr[a][j] - corr[bb][j], "ci_lo": lo, "ci_hi": hi})
    shares, diffs = pd.DataFrame(rows), pd.DataFrame(diffs)
    shares.to_csv(out / "shares.csv", index=False)
    diffs.to_csv(out / "diffs.csv", index=False)

    pc = lambda v: f"{v * 100:.0f}%"  # noqa: E731
    pp = lambda v: "0" if round(v * 100) == 0 else f"{v * 100:+.0f}".replace("-", "−")  # noqa: E731
    kf = lambda v: "—" if pd.isna(v) else f"{v:.2f}".replace(".", ",")  # noqa: E731
    nt = {s: int(smask[s].sum()) for s in SOURCES}
    L = ["# RQ2 з поправкою на помилки LLM (prediction-powered inference)", "",
         f"Корпус: {int(cmask['poster'].sum())} плакатів, {int(cmask['comment'].sum())} коментарів (мітки LLM). "
         f"Поправка: test-одиниці ручної розмітки, плакатів {nt['poster']}, коментарів {nt['comment']} "
         f"(ua {nt['comment_ua']}, ua_en {nt['comment_ua_en']}, intl {nt['comment_intl']}). "
         f"Частки серед одиниць на тему. 95% ДІ: бутстреп корпусу (по тредах) і вибірки разом, B = {args.b}.", "",
         f"Без людської мітки: {info['no_human']} одиниць; порожніх полів на одиницях на тему: {info['blank_fields']} "
         "(для них поправки немає).", "",
         "κ людей — узгодженість анотаторів на спільних одиницях (плакати / коментарі). Де вона нижча за ~0,4, "
         "сама «істина» ненадійна, і поправка цього не виправляє.", ""]
    for f in R.CATEGORICAL + R.BINARY:
        kp, kc = kap.get(("poster", f), np.nan), kap.get(("comment", f), np.nan)
        L += [f"## {f} (κ людей: {kf(kp)} / {kf(kc)})",
              "| клас | плакати LLM | плакати з поправкою | коментарі LLM | коментарі з поправкою | різниця з поправкою, в. п. |",
              "|---|---|---|---|---|---|"]
        for c in R.CLASSES.get(f, ["1"]):
            g = lambda s: shares[(shares.field == f) & (shares["class"] == c) & (shares.source == s)].iloc[0]  # noqa: E731
            dd = diffs[(diffs.field == f) & (diffs["class"] == c) & (diffs.contrast == "poster - comment")].iloc[0]
            p, q = g("poster"), g("comment")
            L.append(f"| {c} | {pc(p.llm)} | {pc(p.corrected)} [{pc(p.ci_lo)}; {pc(p.ci_hi)}] | {pc(q.llm)} "
                     f"| {pc(q.corrected)} [{pc(q.ci_lo)}; {pc(q.ci_hi)}] | {pp(dd.corrected)} [{pp(dd.ci_lo)}; {pp(dd.ci_hi)}] |")
        L.append("")
    (out / "report.md").write_text("\n".join(L), encoding="utf-8")
    print(f"saved to {out}")
    print(f"test units: {nt}; {info}")
    show = shares[shares.source.isin(["poster", "comment"])].copy()
    show["shift"] = show.corrected - show.llm
    print("largest corrections (percentage points):")
    print(show.reindex(show["shift"].abs().sort_values(ascending=False).index).head(12)
          [["field", "class", "source", "llm", "corrected", "ci_lo", "ci_hi", "kappa_people"]]
          .to_string(index=False, float_format=lambda v: f"{v:.2f}"))


if __name__ == "__main__":
    main()
