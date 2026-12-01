"""
RQ1 chart: Reddit's attention to Fedorov after the appointment and after the dismissal, on one scale.

  event_study : comments mentioning Fedorov per 10,000 comments of our 8 subreddits, by day from the event

Both series are Reddit, so ink (dismissal) and grey (appointment); red is kept for the posters.

Input : data/analysis/event_study/{daily,summary}.csv (scripts/reddit/event_study.py)
Output: reports/figures/hw4/ (or $HW4_FIG_DIR)
Usage : python scripts/viz/fig_event.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import BOLD, CONTEXT, INK, INK2, NB, WIDTH, apply, header, note, num, save  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
ES = ROOT / "data" / "analysis" / "event_study"
FIG_NO = 3  # final numbers are set when the report is assembled


def thousands(v):
    return f"{v:,.0f}".replace(",", NB)


def event_study():
    d = pd.read_csv(ES / "daily.csv")
    d = d[d.group == "all"]
    sm = pd.read_csv(ES / "summary.csv").set_index(["event", "group"])
    dis = d[d.event == "dismissal"].sort_values("day")
    app = d[d.event == "appointment"].sort_values("day")
    exd, exa = sm.loc[("dismissal", "all")].excess_0_30, sm.loc[("appointment", "all")].excess_0_30
    pk, pa = sm.loc[("dismissal", "all")], sm.loc[("appointment", "all")]

    fig = plt.figure(figsize=(WIDTH, 3.5))
    ax = fig.add_axes([0.1, 0.2, 0.86, 0.55])
    w = dis[dis.day.between(0, 30)]
    ax.fill_between(w.day, 0, w.rate, color=INK, alpha=0.09, lw=0, zorder=1)
    ax.plot(app.day, app.rate, color=CONTEXT, lw=1.5, zorder=2)
    ax.plot(dis.day, dis.rate, color=INK, lw=1.8, zorder=3)
    ax.axvline(0, color=INK2, lw=0.6, ls=(0, (2, 2)), zorder=0)

    def at(day):
        return dis.set_index("day").rate[day]

    ax.text(1.8, pk.peak_rate, f"16.07: {pk.peak_rate:.0f}", fontsize=8.5, color=INK, fontproperties=BOLD, va="center")
    ax.text(3.2, 210, "звільнення\n15.07.2026", fontsize=8.5, color=INK, fontproperties=BOLD, va="center",
            linespacing=1.15)
    ax.text(-12.5, 30, f"призначення\n14.01.2026: пік {num(pa.peak_rate, 1, sign=False)}", fontsize=8.5, color=INK2,
            va="center", linespacing=1.15)
    ax.text(13, 48, f"увага за 30 днів (затінено):\n{thousands(exd)} проти {thousands(exa)} у призначення",
            fontsize=7.5, color=INK2, va="center", linespacing=1.25)
    ax.annotate("21–22.07: шостий-сьомий день протестів,\n21.07 зустріч Зеленського з Федоровим", xy=(7, at(7)),
                xytext=(10, 150), fontsize=7.5, color=INK2, va="center", linespacing=1.25,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=2, shrinkB=3))
    ax.annotate("19.08: сплеск після заклику\nФедорова до виборів (18.08, 22:03)", xy=(35, at(35)), xytext=(24, 215), fontsize=7.5,
                color=INK2, va="center", linespacing=1.25,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=2, shrinkB=3))
    ax.set_xlim(-13, 45)
    ax.set_ylim(0, 310)
    ax.spines["left"].set_visible(False)
    ax.set_xticks([-10, 0, 10, 20, 30, 40], [num(-10, 0), "день 0", "10", "20", "30", "40 днів"])
    ax.set_yticks([0, 100, 200, 300], ["0", "100", "200", "300"])
    ax.text(-13, 318, f"згадок на 10{NB}тис. коментарів", fontsize=7.5, color=INK2, ha="left", va="bottom")
    ax.yaxis.grid(True)
    ax.tick_params(axis="y", labelsize=8, colors=INK2)
    header(fig, FIG_NO, "Звільнення: на порядок більше уваги Reddit, ніж призначення",
           f"Коментарі зі згадкою Федорова на 10{NB}тис. коментарів восьми сабредітів, за днями від події", size=12)
    note(fig, "День 0: 14.01.2026 (Верховна Рада призначила Федорова міністром оборони) і 15.07.2026 (звільнення, увечері).\n"
              f"Увага: сума за дні 0–30 понад рівень до події (дні −13…−4), згадок на 10{NB}тис. × днів; "
              f"{thousands(exd)} / {thousands(exa)} ≈ {exd / exa:.0f}. Пік: {pk.peak_rate:.0f} проти {num(pa.peak_rate, 1, sign=False)}.\n"
              "Січневий рівень дуже низький, тож відношення неточне; надійний порядок величини. Липнева увага включає й протести.")
    return save(fig, "event_study")


if __name__ == "__main__":
    apply()
    print(event_study())
