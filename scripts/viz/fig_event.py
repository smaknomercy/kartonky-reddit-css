"""
RQ1 chart: Reddit's attention to Fedorov after the appointment and after the dismissal, on one scale.

  event_study : comments mentioning Fedorov per 10,000 comments of our 8 subreddits, by day from the event

Input : data/analysis/event_study/{daily,summary}.csv (scripts/reddit/event_study.py)
Output: reports/figures/hw4/
Usage : python scripts/viz/fig_event.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import BOLD, CONTEXT, INK, INK2, MARKER, NB, WIDTH, apply, header, note, num, save  # noqa: E402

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
    ratio = sm.loc[("dismissal", "all")].excess_0_30 / sm.loc[("appointment", "all")].excess_0_30

    fig = plt.figure(figsize=(WIDTH, 3.4))
    ax = fig.add_axes([0.09, 0.2, 0.86, 0.56])
    ax.plot(app.day, app.rate, color=CONTEXT, lw=1.4, zorder=2)
    ax.plot(dis.day, dis.rate, color=MARKER, lw=1.9, zorder=3)
    ax.axvline(0, color=INK2, lw=0.6, ls=(0, (2, 2)), zorder=1)

    def at(day):
        return dis.set_index("day").rate[day]

    pk = sm.loc[("dismissal", "all")]
    ax.annotate(f"16.07: {pk.peak_rate:.0f}", xy=(1, pk.peak_rate), xytext=(4, pk.peak_rate - 8),
                fontsize=8.5, color=INK, fontproperties=BOLD, va="center")
    ax.annotate("21–22.07: протести тривають,\nЗеленський зустрічається з Федоровим", xy=(7, at(7)),
                xytext=(10, 150), fontsize=7.5, color=INK2, va="center", linespacing=1.25,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=2, shrinkB=3))
    ax.annotate("19.08: Федоров закликає\nдо виборів", xy=(35, at(35)), xytext=(27, 165), fontsize=7.5,
                color=INK2, va="center", linespacing=1.25,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=0.6, shrinkA=2, shrinkB=3))
    ax.text(13, 270, "звільнення (15.07)", color=MARKER, fontsize=8.5, fontproperties=BOLD, va="bottom")
    pa = sm.loc[("appointment", "all")]
    ax.text(13, 244, f"призначення (14.01): пік {num(pa.peak_rate, 1, sign=False)}", color=INK2, fontsize=8.5,
            va="bottom")
    ax.set_xlim(-13, 45)
    ax.set_ylim(0, 310)
    ax.set_xticks([-10, 0, 10, 20, 30, 40], [num(-10, 0), "0", "10", "20", "30", f"40 днів"])
    ax.set_yticks([0, 100, 200, 300], ["0", "100", "200", "300"])
    ax.yaxis.grid(True)
    ax.tick_params(axis="y", labelsize=8, colors=INK2)
    ax.text(0.5, 300, "день події", fontsize=7.5, color=INK2, ha="left", va="center")
    header(fig, FIG_NO, f"Звільнення привернуло в {ratio:.0f} разів більше уваги Reddit, ніж призначення",
           f"Коментарі зі згадкою Федорова на 10{NB}тис. коментарів восьми сабредітів, за днями від події", size=12.5)
    note(fig, "День 0: 14.01.2026 (Верховна Рада призначила Федорова міністром оборони) і 15.07.2026 (звільнення, увечері).\n"
              f"Увага за 30 днів понад рівень до події: {thousands(sm.loc[('dismissal', 'all')].excess_0_30)} проти "
              f"{thousands(sm.loc[('appointment', 'all')].excess_0_30)} (згадок на 10{NB}тис. × днів). Рівень до події: дні −13…−4.")
    return save(fig, "event_study")


if __name__ == "__main__":
    apply()
    print(event_study())
