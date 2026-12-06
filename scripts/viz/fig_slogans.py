"""
"The language of the street": the slogans that the most people carried, and in how many cities.

A slogan family joins spelling variants of one slogan (regular expressions on text_norm); a poster can
belong to several families. Possible re-uploads are dropped, every other poster counts. A profane variant
is shown by its milder twin from the same family.

Input : data/clean/kartonky_clean.csv
Output: reports/figures/hw4/slogans.png (or $HW4_FIG_DIR) and data/analysis/slogans/slogans.csv
Usage : python scripts/viz/fig_slogans.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import CLEAN  # noqa: E402
from theme import BOLD, INK, INK2, MARKER, NB, SLIDE, WIDTH, apply, header, note, num, save  # noqa: E402

TABLET = "#dcc7a1"  # darker cardboard behind a slogan; no data sits on it

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "data" / "analysis" / "slogans"
FIG_NO = 7  # final numbers are set when the report is assembled
FAMILIES = {  # shown text: pattern on text_norm (lower case)
    "Поверніть Федорова": r"верніть федорова",
    "Сирського геть / у відставку": r"сирського (?:у відставку|геть)",
    "Федорова вирніт": r"вирн[іи]т",
    "Міняйте полонених, а не Федорова!": r"полонених,? а не федорова",
    "Нахіба мені система, що працює проти мене": r"система,? (?:що|яка) працює проти мене",
    "Донать на русоріз": r"донать на русоріз",
    "Вибачте за незручності, ми тут змінюємо світ": r"вибачте за незручн",
    "Сирський чорт": r"сирський чорт",
    "Змінимось або загинемо": r"змінимос[ья] або загинемо",
    "Монстри на канікулах": r"монстри на канікулах",
}


def counts():
    k = pd.read_csv(CLEAN / "kartonky_clean.csv", dtype={"id": str})
    k = k[k.has_text & k.text.notna() & (k.possible_reupload != True)]  # noqa: E712
    t = k.text_norm.fillna("")
    rows = []
    for name, pat in FAMILIES.items():
        x = k[t.str.contains(pat, case=False, regex=True)]
        rows.append({"slogan": name, "posters": len(x), "cities": x.city_norm.nunique(),
                     "first_reliable_date": x[x.date_reliable == True].date_local.min()})  # noqa: E712
    OUT.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(rows).sort_values("posters", ascending=False).reset_index(drop=True)
    df.to_csv(OUT / "slogans.csv", index=False)
    return df, len(k)


def plural(n, one, few, many):
    """Ukrainian plural: 1 плакат, 2 плакати, 5 плакатів (11-14 take the many form)."""
    n = abs(int(n))
    if n % 10 == 1 and n % 100 != 11:
        return one
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return few
    return many


def slogans():
    df, n_all = counts()
    rq2 = pd.read_csv(ROOT / "data" / "analysis" / "rq2_corrected_all" / "shares.csv", dtype={"class": str})
    rq2 = rq2.set_index(["field", "class", "source"]).corrected
    fig = plt.figure(figsize=(WIDTH, 5.1))
    ax = fig.add_axes([0.02, 0.15, 0.8, 0.69])
    n = len(df)
    top = int(df.posters.max())
    # bar and its count sit under the slogan tablet; on slides the count text is larger relative to the gap,
    # so it goes a bit lower to stay clear of the tablet above it
    bar_y = -0.33 if SLIDE else -0.24
    for i, r in df.iterrows():
        y = (n - 1 - i) * 1.0
        ax.barh(y + bar_y, r.posters, height=0.2, color=MARKER, lw=0)
        mark = "*" if r.slogan.startswith("Нахіба") and not SLIDE else ""  # the footnote is not drawn on slides
        ax.text(0, y + 0.17, f"{r.slogan}{mark}", fontsize=9, color=INK, fontproperties=BOLD, va="center", ha="left",
                bbox=dict(boxstyle="round,pad=0.28,rounding_size=0.15", fc=TABLET, ec="none"))
        share = num(r.posters / n_all * 100, 1, sign=False)
        lab = (f"{r.posters} {plural(r.posters, 'плакат', 'плакати', 'плакатів')} ({share}%) · "
               f"{r.cities} {plural(r.cities, 'місто', 'міста', 'міст')}") if i == 0 else f"{r.posters} · {r.cities}"
        ax.text(r.posters + 1.5, y + bar_y, lab, va="center", ha="left", fontsize=8.5 if i else 9, color=INK,
                fontproperties=BOLD if i == 0 else None)
    ax.set_ylim(-0.7, n - 0.55)
    ax.set_yticks([])
    ax.set_xlim(0, top * 1.35)
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    # irony and memes in the whole corpus, corrected
    box = (f"Іронія: {rq2[('irony', '1', 'poster')] * 100:.0f}% плакатів\nі {rq2[('irony', '1', 'comment')] * 100:.0f}% коментарів Reddit\n\n"
           f"Меми й поп-культура:\n{rq2[('reference', 'meme_popculture', 'poster')] * 100:.0f}% плакатів і "
           f"{rq2[('reference', 'meme_popculture', 'comment')] * 100:.0f}% коментарів")
    fig.text(0.72, 0.42, box, fontsize=8.5, color=INK, va="top", ha="left", linespacing=1.3)
    fig.text(0.72, 0.205, "з поправкою за ручною\nрозміткою; анотатори узгоджені\nслабко (іронія: каппа 0,35–0,43)", fontsize=7.5,
             color=INK2, va="top", ha="left", linespacing=1.3)
    r0 = df.iloc[0]
    header(fig, FIG_NO, f"Навіть найчастіше гасло є лише на {num(r0.posters / n_all * 100, 1, sign=False)}% плакатів",
           f"Десять найчастіших гасел; «{r0.slogan}»: {r0.posters} з {n_all:,} плакатів, {r0.cities} міст"
           .replace(f"{n_all:,}", f"{n_all:,}".replace(",", NB)),
           size=12.5)
    note(fig, "Варіанти написання одного гасла об'єднано; один плакат може містити кілька гасел. «Вирніт» трапляється як окремий,\n"
              "характерно написаний варіант, тому показаний окремо. Повторні завантаження відкинуто.\n"
              "* Пом'якшений двійник нецензурного варіанта з тієї ж родини.".replace("'", "ʼ"))
    return save(fig, "slogans")


if __name__ == "__main__":
    apply()
    print(slogans())
