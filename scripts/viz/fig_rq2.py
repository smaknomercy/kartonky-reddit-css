"""
RQ2 charts ("what did the street say, what did Reddit discuss") and the validation chart.

  rq2_speech     : main type of statement, posters vs Reddit comments (corrected shares, 95% CI)
  rq2_targets    : who is addressed or discussed: Syrskyi, Fedorov, Zelensky (corrected shares, 95% CI)
  rq2_correction : LLM share vs the share corrected with the manual annotation (as team 8, best_works p. 20)
  rq2_demands    : which demand, posters vs comments (corrected shares, 95% CI)
  rq2_tone       : negative tone: posters vs the three Reddit groups (corrected shares, 95% CI)

Colour roles shared by every chart: red = posters (the street), ink = Reddit comments, grey = model / context.
Series are named directly at the first row; no legends.

Input : data/analysis/rq2_corrected_all/shares.csv (scripts/analysis/rq2_corrected.py)
Output: reports/figures/hw4/ (or $HW4_FIG_DIR)
Usage : python scripts/viz/fig_rq2.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.lines import Line2D

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import (BOLD, CONTEXT, GRID, GROUP_COLORS, GROUP_LABELS, GROUPS, INK, INK2, MARKER, NB, PP,  # noqa: E402
                   SLIDE, SURFACE, WIDTH, apply, header, note, save)

ROOT = Path(__file__).resolve().parents[2]
SHARES = ROOT / "data" / "analysis" / "rq2_corrected_all" / "shares.csv"
FIG_NO = {"speech": 4, "targets": 5, "demands": 6, "tone": 10, "correction": 11}  # final numbers are set when the report is assembled
POSTER, COMMENT = MARKER, INK
N_TEST = "274 плакати і 274 коментарі"


def pct(v):
    return f"{v * 100:.0f}%"


def load():
    s = pd.read_csv(SHARES, dtype={"class": str})
    return s.set_index(["field", "class", "source"])


def dumbbell(ax, rows, s, labelled=(), names_at=0, dy=0.1, off=0.3):
    """rows: [(y label, field, class)], top to bottom. Posters red above, comments ink below, 95% CI as lines.
    Values of `labelled` rows are written over the red dot and under the black one; the row `names_at`
    also carries the series names."""
    n = len(rows)
    for i, (lab, f, c) in enumerate(rows):
        y = n - 1 - i
        p, q = s.loc[(f, c, "poster")], s.loc[(f, c, "comment")]
        ax.hlines(y, min(p.corrected, q.corrected) * 100, max(p.corrected, q.corrected) * 100,
                  color=GRID, lw=3.2, zorder=1)
        for r, col, d in [(p, POSTER, dy), (q, COMMENT, -dy)]:
            ax.hlines(y + d, r.ci_lo * 100, r.ci_hi * 100, color=col, lw=1.3, alpha=0.9, zorder=2)
            ax.plot(r.corrected * 100, y + d, "o", color=col, ms=6.5, mec=SURFACE, mew=1.2, zorder=3)
        if (f, c) in labelled or i == names_at:
            for r, col, d, va, name in [(p, POSTER, off, "bottom", "плакати"), (q, COMMENT, -off, "top", "коментарі")]:
                txt = pct(r.corrected) if i != names_at else f"{name} {pct(r.corrected)}"
                bold = (f, c) in labelled
                near0 = r.corrected * 100 < 3  # keep the label off the row names
                ax.text(r.corrected * 100 + (0.45 if near0 else 0), y + (d * 0.55 if near0 else d), txt, ha="left" if near0 else "center",
                        va=va, fontsize=8.5 if bold else 8, color=col, fontproperties=BOLD if bold else None, zorder=4)
    ax.set_yticks(range(n), [r[0] for r in rows][::-1])
    ax.set_ylim(-0.75, n - 0.25)
    ax.tick_params(axis="y", length=0)


def x_axis(ax, top, step, lo=-2, hi=None):
    ax.set_xlim(lo, hi or top + 4)
    ticks = list(range(0, top + 1, step))
    ax.set_xticks(ticks, [str(t) for t in ticks[:-1]] + [f"{ticks[-1]}%"])
    ax.spines["bottom"].set_bounds(0, top)
    ax.xaxis.grid(True)


def speech(s):
    # on the slide the big 43% sits next to this chart, so the row says it counts the main type only
    rows = [("вимога\n(головний тип)" if SLIDE else "вимога", "speech_act", "demand"), ("заклик", "speech_act", "rally"),
            ("обурення", "speech_act", "outrage"), ("підтримка", "speech_act", "support"),
            ("інформування", "speech_act", "information"), ("обговорення", "speech_act", "discussion")]
    fig = plt.figure(figsize=(WIDTH, 3.95))
    ax = fig.add_axes([0.16, 0.25, 0.80, 0.57])
    dumbbell(ax, rows, s, labelled={("speech_act", "demand"), ("speech_act", "rally"),
                                    ("speech_act", "outrage"), ("speech_act", "discussion")})
    x_axis(ax, 60, 20, hi=66)
    # the slogan, tied to the red dot of the demand row
    y0 = len(rows) - 1
    d = s.loc[("speech_act", "demand", "poster")].corrected * 100
    ax.annotate("Міняйте полонених,\nа не Федорова!", xy=(d + 2.2, y0 + 0.1), xytext=(41, y0 - 0.05),
                fontsize=12, color=INK, fontproperties=BOLD, va="center", ha="left", linespacing=1.1,
                arrowprops=dict(arrowstyle="-", color=INK, lw=0.6, shrinkA=3, shrinkB=2))
    ax.text(41, y0 - 1.02, "плакат, Київ, 16.07.2026; гасло\nна 31 плакаті в 16 містах (рис. 7)", fontsize=7.5,
            color=INK2, ha="left", va="center", linespacing=1.25)
    header(fig, FIG_NO["speech"], "Більшість плакатів вимагає чи закликає, половина коментарів обговорює",
           "Головний тип висловлювання тексту: частка текстів на тему, з поправкою за ручною розміткою, 95% ДІ", size=12)
    note(fig, "Плакати: 3 721 унікальний текст архіву Kartonky. Коментарі: 13 786 коментарів 8 сабредітів зі згадкою Федорова\n"
              f"в тексті або в заголовку треду, 1.07–31.08.2026. Один головний тип на текст (сума 100%, «інше» 3–4% не показано);\n"
              f"будь-яку вимогу, зокрема в обуренні чи заклику, містять 43% плакатів (рис.{NB}{FIG_NO['correction']}).\n"
              f"Поправка: {N_TEST} ручної розмітки.")
    return save(fig, "rq2_speech")


def targets(s):
    rows = [("Сирський", "target_syrskyi", "1"), ("Федоров", "target_fedorov", "1"),
            ("Зеленський", "target_zelensky", "1")]
    fig = plt.figure(figsize=(WIDTH, 2.9))
    ax = fig.add_axes([0.16, 0.27, 0.62, 0.48])
    dumbbell(ax, rows, s, labelled={("target_syrskyi", "1"), ("target_zelensky", "1")}, dy=0.09, off=0.22)
    x_axis(ax, 30, 10, lo=-1, hi=34)
    p, q = s.loc[("target_fedorov", "1", "poster")], s.loc[("target_fedorov", "1", "comment")]
    ax.text(max(p.ci_hi, q.ci_hi) * 100 + 1.2, 1, f"{pct(p.corrected)} і {pct(q.corrected)}:\nрізниця в межах похибки",
            ha="left", va="center", fontsize=7.5, color=INK2, linespacing=1.25)
    header(fig, FIG_NO["targets"], "Сирського плакати називають удвічі частіше, Зеленського втричі рідше",
           "Частка текстів, де людина є адресатом або предметом розмови, з поправкою за ручною розміткою, 95% ДІ", size=12.5)
    note(fig, "Текст може мати кількох адресатів. Плакати: 3 721 унікальний текст; коментарі: 13 786, відібрані за згадкою Федорова\n"
              "в тексті або в заголовку треду, тож порівняння щодо Федорова зміщене відбором. Інші адресати («система», уряд,\n"
              f"Росія) у додатку. Поправка: {N_TEST} ручної розмітки.")
    return save(fig, "rq2_targets")


def demands(s):
    rows = [("звільнити Сирського", "demand_main", "dismiss_syrskyi"),
            ("повернути Федорова", "demand_main", "return_fedorov"),
            ("військова політика", "demand_main", "military_policy"),
            ("інші кадрові рішення", "demand_main", "other_personnel"),
            ("пояснити, почути людей", "demand_main", "listen_explain"),
            ("вибори", "demand_main", "elections")]
    fig = plt.figure(figsize=(WIDTH, 3.7))
    ax = fig.add_axes([0.25, 0.27, 0.71, 0.54])
    dumbbell(ax, rows, s, labelled={("demand_main", "dismiss_syrskyi"), ("demand_main", "return_fedorov"),
                                    ("demand_main", "elections")})
    x_axis(ax, 20, 5, lo=-0.8, hi=21)
    header(fig, FIG_NO["demands"], "Вулиця вимагає звільнити Сирського і повернути Федорова, Reddit майже ні",
           "Головна вимога тексту: частка текстів на тему, з поправкою за ручною розміткою, 95% ДІ", size=12)
    note(fig, "Хоч якусь вимогу містять 43% плакатів і 7% коментарів; тексти без вимоги не показано. Обмін полонених окремим\n"
              "класом не виділяли (52 плакати, здебільшого «Міняйте полонених, а не Федорова!»). Плакати: 3 721 унікальний текст;\n"
              f"коментарі: 13 786, відібрані за згадкою Федорова (у тексті чи заголовку треду). Поправка: {N_TEST}\nручної розмітки.")
    return save(fig, "rq2_demands")


def tone(s):
    rows = [("плакати", "poster", POSTER), ("усі коментарі Reddit", "comment", COMMENT)] + \
           [(GROUP_LABELS[g], f"comment_{g}", INK2 if SLIDE else GROUP_COLORS[g]) for g in GROUPS]
    fig = plt.figure(figsize=(WIDTH, 3.2))
    ax = fig.add_axes([0.27, 0.27, 0.66, 0.48])
    n = len(rows)
    for i, (lab, src, col) in enumerate(rows):
        y = n - 1 - i
        r = s.loc[("sentiment", "negative", src)]
        ax.hlines(y, r.ci_lo * 100, r.ci_hi * 100, color=col, lw=1.4, zorder=2)
        ax.plot(r.corrected * 100, y, "o", color=col, ms=7, mec=SURFACE, mew=1.2, zorder=3)
        ax.text(r.ci_hi * 100 + 1.5, y, pct(r.corrected), ha="left", va="center", fontsize=9, color=col,
                fontproperties=BOLD, zorder=5, bbox=dict(boxstyle="square,pad=0.08", fc=SURFACE, ec="none"))
    ax.set_yticks(range(n), [r[0] for r in rows][::-1])
    for t, (_, src, _) in zip(ax.get_yticklabels()[::-1], rows):
        if src in ("poster", "comment"):
            t.set_fontproperties(BOLD)
    ax.set_ylim(-0.6, n - 0.4)
    ax.tick_params(axis="y", length=0)
    ax.axhline(n - 1.5, color=GRID, lw=0.8)
    x_axis(ax, 80, 20, lo=0, hi=84)
    d = pd.read_csv(SHARES.with_name("diffs.csv"), dtype={"class": str})
    d = d[(d.field == "sentiment") & (d["class"] == "negative") & (d.contrast == "poster - comment_ua")].iloc[0]
    pp_ = lambda v: f"{v * 100:+.0f}".replace("-", "−")  # noqa: E731
    lo_, hi_ = s.loc[("sentiment", "negative", "comment_intl")].corrected, s.loc[("sentiment", "negative", "comment_ua")].corrected
    header(fig, FIG_NO["tone"], f"Плакати негативніші за кожну групу Reddit: 68% проти {lo_ * 100:.0f}–{pct(hi_)}",
           "Частка текстів на тему з негативною тональністю, з поправкою за ручною розміткою, 95% ДІ", size=12.5)
    note(fig, f"Найменша різниця, плакати мінус українські спільноти: {pp_(d.corrected)} {PP} [{pp_(d.ci_lo)}; {pp_(d.ci_hi)}]. "
              f"Українські спільноти\nнегативніші за міжнародні: +22 {PP} [+4; +42] (поправка в групі спирається приблизно на 90 текстів ручної розмітки).\n"
              "Коментарі зі згадкою Федорова, 1.07–31.08.2026. Тональність визначала LLM; XLM-RoBERTa відкинуто після перевірки (додаток Г).")
    return save(fig, "rq2_tone")


def correction(s):
    blocks = [("ПЛАКАТИ", "poster", POSTER, [("вимога будь-де в тексті", "has_demand", "1"),
                                              ("адресат: «система»", "target_system", "1"),
                                              ("обурення (головний тип)", "speech_act", "outrage"),
                                              ("вимога звільнити Сирського", "demand_main", "dismiss_syrskyi")]),
              ("КОМЕНТАРІ", "comment", COMMENT, [("нейтрально про Федорова", "fedorov_stance", "neutral"),
                                                 ("негативний тон", "sentiment", "negative"),
                                                 ("адресат: Федоров", "target_fedorov", "1")])]
    fig = plt.figure(figsize=(WIDTH, 4.15))
    ax = fig.add_axes([0.3, 0.2, 0.52, 0.6])
    y, ticks, labels, sep = 0, [], [], None
    for name, src, col, rows in blocks[::-1]:
        for lab, f, c in rows[::-1]:
            r = s.loc[(f, c, src)]
            right = r.corrected >= r.llm
            end = (r.ci_lo if right else r.ci_hi) * 100
            if abs(end - r.llm * 100) > 1.5:
                ax.annotate("", xy=(end, y), xytext=(r.llm * 100, y),
                            arrowprops=dict(arrowstyle="-|>", color=CONTEXT, lw=1, shrinkA=4, shrinkB=1, mutation_scale=7))
            ax.hlines(y, r.ci_lo * 100, r.ci_hi * 100, color=col, lw=1.3, zorder=2)
            ax.plot(r.llm * 100, y, "o", color=CONTEXT, ms=6, mec=SURFACE, mew=1, zorder=3)
            ax.plot(r.corrected * 100, y, "o", color=col, ms=6.5, mec=SURFACE, mew=1.2, zorder=4)
            ax.text(1.10, y, pct(r.llm), transform=ax.get_yaxis_transform(), ha="right", va="center",
                    fontsize=8.5, color=INK2)
            ax.text(1.27, y, pct(r.corrected), transform=ax.get_yaxis_transform(), ha="right", va="center",
                    fontsize=9, color=col, fontproperties=BOLD)
            ticks.append(y)
            labels.append(lab)
            y += 1
        ax.annotate(name, xy=(0.012, y - 0.3), xycoords=("figure fraction", "data"), fontsize=7.5, color=INK2,
                    fontproperties=BOLD, va="center", ha="left")
        if sep is None:
            sep = y - 0.05
        y += 0.5
    ax.set_yticks(ticks, labels)
    ax.set_ylim(-0.6, y - 0.55)
    ax.tick_params(axis="y", length=0)
    x_axis(ax, 60, 20, lo=0, hi=60)
    # full-width separator between the blocks
    yf = ax.transData.transform((0, sep))[1] / fig.dpi / fig.get_figheight()
    fig.add_artist(Line2D([0.012, 0.97], [yf, yf], color=GRID, lw=0.8))
    # column heads with their markers instead of a legend
    yh = y - 0.75
    tr = ax.get_yaxis_transform()
    ax.plot(1.02, yh, "o", color=CONTEXT, ms=5, transform=tr, clip_on=False)
    ax.text(1.10, yh, "LLM", transform=tr, ha="right", va="center", fontsize=7.5, color=INK2)
    ax.plot(1.165, yh, "o", color=INK, ms=5, transform=tr, clip_on=False)
    ax.text(1.27, yh, "після", transform=tr, ha="right", va="center", fontsize=7.5, color=INK2)
    header(fig, FIG_NO["correction"], "Поправка діє в обидва боки: вимог на плакатах більше, «системи» менше",
           "Частка текстів за LLM (сірим) і після поправки за ручною розміткою, з 95% довірчим інтервалом", size=12.5)
    note(fig, f"Сім найбільших поправок (від 7{NB}{PP}) серед показників звіту; доповнювальні класи («вимоги немає», «не згадано»)\n"
              f"не показано. Поправка: частка LLM на корпусі плюс середня різниця «люди мінус LLM» на {N_TEST}\n"
              "ручної розмітки (prediction-powered inference, Angelopoulos et al., 2023). ДІ: бутстреп корпусу (по тредах) і розмітки.")
    return save(fig, "rq2_correction")


if __name__ == "__main__":
    apply()
    s = load()
    for f in (speech, targets, demands, tone, correction):
        print(f(s))
