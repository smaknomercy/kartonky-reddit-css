"""
H3 chart: media -> first big thread -> wave of comments, for the two news events.

  h3_events : one panel per event, hours from the trigger publication in Ukrainska Pravda (Kyiv time);
              bars = Fedorov comments per hour (all 8 subreddits); on a rail above the bars:
              grey diamonds = articles, ink circle = the first big thread, ink tick = the first hour
              with >= 20 Fedorov comments.

Publication times were read by hand from the article pages (Anton, news/results_events_domains.md);
thread times and sizes are from data/news/final/events_first_threads.csv (dataset folder hw4/news/). Order in time, not cause.

Input : data/analysis/h3_events/hourly.csv (scripts/reddit/h3_hourly.py)
Output: reports/figures/hw4/h3_events.png (or $HW4_FIG_DIR)
Usage : python scripts/viz/fig_h3.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import BOLD, CONTEXT, INK, INK2, NB, SURFACE, WIDTH, apply, header, note, save  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
HOURLY = ROOT / "data" / "analysis" / "h3_events" / "hourly.csv"
FIG_NO = 2  # final numbers are set when the report is assembled
WAVE = 20   # Fedorov comments per hour that count as "the wave"
X0, X1 = -8, 28
FIRST = 6   # hours after the article shown as the first wave (darker bars)
EVENTS = {
    "E1": dict(title="15.07: звільнення Федорова", trigger="2026-07-15 20:02",
               articles=[("2026-07-15 20:02", "УП"), ("2026-07-15 20:15", "KI")],
               thread=("2026-07-15 20:45", "r/ukraine", 240),
               rumour=("2026-07-15 14:48", "2026-07-15 16:41", 38)),
    "E2": dict(title="18.08: Федоров закликає до виборів", trigger="2026-08-18 22:03",
               articles=[("2026-08-18 22:03", "УП"), ("2026-08-18 22:23", "KI")],
               thread=("2026-08-18 22:27", "r/ukraine", 386), rumour=None),
}


def hrs(ts, t0):
    return (pd.Timestamp(ts) - pd.Timestamp(t0)) / pd.Timedelta(hours=1)


def minutes(a, b):
    return int(round((pd.Timestamp(b) - pd.Timestamp(a)) / pd.Timedelta(minutes=1)))


def panel(ax, ev, h):
    e = EVENTS[ev]
    t0 = e["trigger"]
    g = h[h.event == ev].copy()
    g["x"] = [hrs(t, t0) + 0.5 for t in g.hour]  # bar in the middle of its clock hour
    g = g[g.x.between(X0, X1)]
    wave = g[g.fed >= WAVE].hour.min()
    first = g.x <= FIRST
    ax.bar(g.x[first], g.fed[first], width=0.78, color=INK, lw=0, zorder=3)
    ax.bar(g.x[~first], g.fed[~first], width=0.78, color=INK, alpha=0.28, lw=0, zorder=3)
    w1 = g[first & (g.x > 0)]
    pk = w1.loc[w1.fed.idxmax()]
    # above the bar, unless a high peak under the minute strip would push the label into its tick labels:
    # then to the right of the bar (the bars after the peak are lower)
    beside = pk.fed > 40 and pk.x < X0 + 0.4 + 13.5 + 1
    ax.text(pk.x + (0.55 if beside else 0), pk.fed if beside else pk.fed + 2, f"{pk.fed} о {pk.hour:%H}:00",
            fontproperties=BOLD, fontsize=8.5, color=INK, ha="left" if beside else "center",
            va="center" if beside else "bottom", zorder=5, bbox=dict(boxstyle="square,pad=0.08", fc=SURFACE, ec="none"))
    ax.axhline(WAVE, color=INK2, lw=0.5, ls=(0, (3, 2)), zorder=2)
    ax.text(X0 + 0.3, WAVE - 1.5, f"поріг хвилі: {WAVE} за годину", fontsize=7.5, color=INK2, ha="left", va="top",
            zorder=4)  # left, under the line: bars there stay low and the peak label above stays clear
    ax.axvline(0, color=INK2, lw=0.5, alpha=0.7, ls=(0, (1.5, 2)), zorder=0)

    # minute strip: article, first big thread, first wave hour
    a0 = e["articles"][0][0]
    tt, sub, nc = e["thread"]
    m_thr, m_wave = minutes(a0, tt), minutes(a0, wave)
    ins = ax.inset_axes([X0 + 0.4, 70, 13.5, 22], transform=ax.transData, zorder=6)
    ins.set_facecolor(SURFACE)
    ins.set_xlim(-6, 96)
    ins.set_ylim(0, 1)
    ins.set_yticks([])
    for s in ("left", "right", "top"):
        ins.spines[s].set_visible(False)
    ins.set_xticks([0, 30, 60, 90], ["0", "30", "60", f"90{NB}хв"])
    ins.tick_params(axis="x", labelsize=7.5, colors=INK2, length=2)
    ins.plot(0, 0.18, "D", ms=4.5, color=CONTEXT, clip_on=False)
    ins.plot(m_thr, 0.18, "o", ms=5.5, color=INK, clip_on=False)
    ins.plot([m_wave, m_wave], [0.02, 0.36], color=INK, lw=1.8, clip_on=False)
    ins.text(0, 0.5, f"стаття\nУП {a0[-5:]}", fontsize=7.5, color=INK2, ha="center", va="bottom", linespacing=1.1)
    close = m_wave - m_thr < 25  # labels would touch: push them apart around the gap
    ins.text(m_thr + (4 if close else 0), 0.5, f"тред\n+{m_thr}{NB}хв", fontsize=7.5, color=INK, fontproperties=BOLD,
             ha="right" if close else "center", va="bottom", linespacing=1.1)
    ins.text(m_wave - (3 if close else 0), 0.5, f"хвиля\n{wave:%H}:00", fontsize=7.5, color=INK,
             ha="left" if close else "center", va="bottom", linespacing=1.1)
    ki = e["articles"][1][0]
    ins.plot(minutes(a0, ki), 0.18, "D", ms=3.5, color=CONTEXT, alpha=0.6, clip_on=False)
    # above the rail line, so the two lines stay clear of the tall bars later in the night
    ins.text(100, 0.18, f"{sub}, {nc} коментарів,\nпосилання на Kyiv Independent", fontsize=7.5,
             color=INK2, ha="left", va="bottom", linespacing=1.15)

    ax.text(X0, 104, e["title"], fontproperties=BOLD, fontsize=9.5, color=INK, ha="left", va="bottom")
    ax.set_xlim(X0, X1)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 40], ["0", "20", "40"])  # no 60 gridline: it would cut through the minute strip
    ax.yaxis.grid(True)
    ax.tick_params(axis="y", labelsize=8, colors=INK2)
    ax.spines["left"].set_visible(False)
    ticks = list(range(-6, X1 + 1, 6))
    ax.set_xticks(ticks, [("0" if t == 0 else f"{t:+d}".replace("-", "−")) for t in ticks])


def h3_events():
    h = pd.read_csv(HOURLY, parse_dates=["hour"])
    fig = plt.figure(figsize=(WIDTH, 5.1))
    a1 = fig.add_axes([0.06, 0.565, 0.92, 0.24])
    a2 = fig.add_axes([0.06, 0.215, 0.92, 0.24])
    panel(a1, "E1", h)
    panel(a2, "E2", h)
    a1.tick_params(axis="x", labelbottom=True)
    a2.set_xlabel("годин від статті в «Українській правді»", fontsize=8, color=INK2, loc="right")
    header(fig, FIG_NO, "Обидва рази хвиля на Reddit почалась менш ніж за годину після статті",
           "Коментарі зі згадкою Федорова за годину; 0 = публікація в «Українській правді», час київський",
           size=11.5)
    note(fig, "Кількість коментарів восьми сабредітів, без поправки на добовий ритм (уночі коментарів загалом менше).\n"
              "Великий тред: перший тред з прізвищем у назві, що набрав понад 200 коментарів; світлий ромб: стаття Kyiv Independent,\n"
              "на яку він посилається. Час статей зчитано зі сторінок видань. 15.07 найперший тред після рішення зʼявився о 20:15\n"
              "(допис у X). Подій лише дві, і порядок у часі не доводить причинності.")
    return save(fig, "h3_events")


if __name__ == "__main__":
    apply()
    print(h3_events())
