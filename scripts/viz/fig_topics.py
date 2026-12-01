"""
Topic dynamics charts: the street and Reddit day by day, and posters by city.

  topics_daily : Fedorov and Syrskyi as addressees, posters (reliable date) vs Reddit comments, 13-24.07
  topics_city  : demands and addressees on posters in the five largest cities

Shares are share_adj from topic_dynamics.py (RQ2 correction on the log-odds scale); the 95% CI of the LLM
share is moved by the same shift (the shift is monotone).

Input : data/analysis/topics_v1/{daily,cities}.csv (scripts/analysis/topic_dynamics.py)
Output: reports/figures/hw4/ (or $HW4_FIG_DIR)
Usage : python scripts/viz/fig_topics.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import BOLD, GRID, INK, INK2, MARKER, NB, SURFACE, WIDTH, apply, header, note, save  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
TOP = ROOT / "data" / "analysis" / "topics_v1"
RQ2 = ROOT / "data" / "analysis" / "rq2_corrected_all" / "shares.csv"
FIG_NO = {"daily": 8, "city": 9}  # final numbers are set when the report is assembled
MIN_N = 50       # poster days below this are not shown
CITIES = ["Київ", "Львів", "Харків", "Одеса", "Дніпро", "інші міста України"]


def logit(p, eps=1e-3):
    p = np.clip(p, eps, 1 - eps)
    return np.log(p / (1 - p))


def expit(x):
    return 1 / (1 + np.exp(-x))


def with_ci(df):
    """Move the CI of the LLM share by the same log-odds shift as share_adj."""
    d = np.where(df.share > 0, logit(df.share_adj) - logit(df.share), 0.0)
    df = df.copy()
    df["lo"] = np.where(df.ci_lo > 0, expit(logit(df.ci_lo) + d), 0.0)
    df["hi"] = expit(logit(df.ci_hi) + d)
    return df


def daily():
    d = with_ci(pd.read_csv(TOP / "daily.csv"))
    d["date"] = pd.to_datetime(d.date)
    a, b = pd.Timestamp("2026-07-13"), pd.Timestamp("2026-07-24")
    panels = [("target_fedorov=1", "згадують Федорова"), ("target_syrskyi=1", "згадують Сирського")]
    fig = plt.figure(figsize=(WIDTH, 4.5))
    axes = [fig.add_axes([0.08, 0.52, 0.8, 0.25]), fig.add_axes([0.08, 0.17, 0.8, 0.25])]
    days = pd.date_range(a, b)
    for k, (ax, (topic, title)) in enumerate(zip(axes, panels)):
        r = d[(d.source == "reddit") & (d.topic == topic) & d.date.between(a, b)].sort_values("date")
        ax.fill_between(r.date, r.lo * 100, r.hi * 100, color=GRID, lw=0, zorder=1)
        ax.plot(r.date, r.share_adj * 100, color=INK, lw=1.6, zorder=2)
        p = d[(d.source == "poster") & (d.topic == topic) & d.date.between(a, b) & (d.n >= MIN_N)].sort_values("date")
        ax.plot(p.date, p.share_adj * 100, color=MARKER, lw=1.1, zorder=3)
        ax.vlines(p.date, p.lo * 100, p.hi * 100, color=MARKER, lw=1.3, zorder=3)
        ax.plot(p.date, p.share_adj * 100, "o", color=MARKER, ms=6.5, mec=SURFACE, mew=1.2, zorder=4)
        last_r, first_p = r.iloc[-1], p.iloc[0]
        ax.text(last_r.date + pd.Timedelta(hours=10), last_r.share_adj * 100, "коментарі", color=INK, fontsize=8.5,
                fontproperties=BOLD, va="center", ha="left")
        ax.text(first_p.date - pd.Timedelta(hours=9), first_p.share_adj * 100 + (4 if k == 1 else 0), "плакати", color=MARKER, fontsize=8.5,
                fontproperties=BOLD, va="center", ha="right")
        # (point, direction, extra offset): labels go where the comments line is not
        marks = [(p.iloc[0], 1, 0), (p.iloc[-1], -1, 2)] if k == 0 else [(p.iloc[0], -1, 4), (p.loc[p.share_adj.idxmax()], 1, 0)]
        for x, up, extra in marks:
            ax.text(x.date + pd.Timedelta(hours=7), x.share_adj * 100 + (3 + extra) * up, f"{x.share_adj * 100:.0f}%", color=MARKER,
                    fontsize=8, fontproperties=BOLD, va="bottom" if up > 0 else "top", ha="left")
        ax.axvline(pd.Timestamp("2026-07-15 21:00"), color=INK2, lw=0.6, ls=(0, (2, 2)), zorder=0)
        ax.axvline(pd.Timestamp("2026-07-21"), color=INK2, lw=0.6, ls=(0, (2, 2)), zorder=0)
        ax.set_xlim(a - pd.Timedelta(hours=12), b + pd.Timedelta(hours=12))
        ax.set_ylim(0, 80)
        ax.set_yticks([0, 20, 40, 60, 80], ["0", "20", "40", "60", "80%"])
        ax.yaxis.grid(True)
        ax.tick_params(axis="y", labelsize=8, colors=INK2)
        ax.set_xticks(days, [f"{x.day:02d}.07" if x.day % 2 == 1 and k == 1 else "" for x in days])
        ax.text(0, 1.04, title, transform=ax.transAxes, fontsize=9.5, color=INK, fontproperties=BOLD, va="bottom")
    axes[0].text(pd.Timestamp("2026-07-15 22:00"), 77, "звільнення,\n15.07 увечері", fontsize=7.5, color=INK2,
                 va="top", linespacing=1.2)
    axes[0].text(pd.Timestamp("2026-07-21 02:00"), 77, "21.07: зустріч Зеленського\nз Федоровим", fontsize=7.5,
                 color=INK2, va="top", linespacing=1.2)
    header(fig, FIG_NO["daily"], "За кілька днів вулиця перемкнулась з Федорова на Сирського",
           "Частка текстів, де людина є адресатом або предметом розмови, з поправкою за ручною розміткою, 95% ДІ", size=12.5)
    shown = d[(d.source == "poster") & (d.n >= MIN_N)].drop_duplicates("date")
    note(fig, f"Плакати на тему: лише з надійною датою, дні з ≥{MIN_N} плакатами (16–20.07, {int(shown.n.sum())} плакатів); "
              f"решту днів (≤26 плакатів) не показано.\n"
              "Коментарі відібрано за згадкою Федорова в тексті або в заголовку треду, тож його частка на Reddit не може сильно впасти.\n"
              "Поправка однакова для всіх днів (припущення), тож порівнювати варто зміну в часі, а не точні рівні.")
    return save(fig, "topics_daily")


def city():
    c = with_ci(pd.read_csv(TOP / "cities.csv"))
    c = c[c.city_grp.isin(CITIES)]
    ref = pd.read_csv(RQ2, dtype={"class": str})
    ref["topic"] = ref.field + "=" + ref["class"]
    ref = ref.set_index(["topic", "source"]).corrected
    panels = [("has_demand=1", "містять вимогу"), ("target_syrskyi=1", "згадують Сирського"),
              ("target_fedorov=1", "згадують Федорова")]
    nn = c[c.topic == "has_demand=1"].set_index("city_grp").n.reindex(CITIES)
    fig = plt.figure(figsize=(WIDTH, 3.6))
    n = len(CITIES)
    span = 0.72 / len(panels)
    for k, (topic, title) in enumerate(panels):
        ax = fig.add_axes([0.25 + k * (span + 0.02), 0.26, span - 0.02, 0.45])
        x = c[c.topic == topic].set_index("city_grp").reindex(CITIES)
        for refv, col, lab in [(ref[(topic, "poster")], MARKER, "усі плакати"), (ref[(topic, "comment")], INK, "Reddit")]:
            ax.axvline(refv * 100, color=col, lw=0.8, ls=(0, (2, 2)), alpha=0.8, zorder=1)
            if k == 0:
                ax.text(refv * 100, n - 0.35, lab, rotation=0, fontsize=7, color=col, ha="center", va="bottom")
        ext = {x.share_adj.idxmin(), x.share_adj.idxmax()}
        for i, city_name in enumerate(CITIES):
            y = n - 1 - i
            r = x.loc[city_name]
            ax.hlines(y, r.lo * 100, r.hi * 100, color=MARKER, lw=1.2, alpha=0.9, zorder=2)
            ax.plot(r.share_adj * 100, y, "o", color=MARKER, ms=5.5, mec=MARKER, mew=0, zorder=3)
            if city_name in ext:
                ax.text(r.hi * 100 + 1.5, y, f"{r.share_adj * 100:.0f}%", zorder=5,
                        fontsize=8, color=MARKER,  # the box masks a dashed reference line behind the label
                        bbox=dict(boxstyle="square,pad=0.1", fc=SURFACE, ec="none"),
                        fontproperties=BOLD, va="center")
        ax.set_ylim(-0.6, n - 0.2)
        labels = [f"{cn} · {int(nn[cn]):,}".replace(",", NB) for cn in CITIES]
        ax.set_yticks(range(n), labels[::-1] if k == 0 else [""] * n)
        ax.tick_params(axis="y", length=0)
        ax.set_xlim(0, 65)
        ax.set_xticks([0, 20, 40, 60], ["0", "20", "40", "60%" if k == len(panels) - 1 else "60"])
        ax.xaxis.grid(True)
        ax.text(0, 1.1, title, transform=ax.transAxes, fontsize=9, color=INK, fontproperties=BOLD, va="bottom")
    big = c[c.topic == "has_demand=1"].set_index("city_grp").share_adj.reindex(CITIES[:5]) * 100
    header(fig, FIG_NO["city"], f"У кожному великому місті вимогу містять {big.min():.0f}–{big.max():.0f}% плакатів, у Reddit "
           f"{ref[('has_demand=1', 'comment')] * 100:.0f}%", "Частка плакатів на тему за містом, з поправкою за ручною розміткою, 95% ДІ; біля міста кількість плакатів", size=12.5)
    note(fig, "П'ять міст з найбільшою кількістю плакатів; усі плакати з текстом, будь-яка дата, повторні завантаження відкинуто\n"
              "(без міста й закордонних). Пунктир: усі плакати і коментарі Reddit (рис. 4–6). Поправка однакова для всіх міст.\n"
              "Найбільша різниця між містами: Сирського згадують 36% плакатів у Дніпрі й 15% в Одесі.".replace("'", "ʼ"))
    return save(fig, "topics_city")


if __name__ == "__main__":
    apply()
    for f in (daily, city):
        print(f())
