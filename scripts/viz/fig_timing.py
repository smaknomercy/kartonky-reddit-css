"""
RQ1 chart: when Reddit and the street reacted, on one time axis (10-31 July 2026).

  timing : top, comments mentioning Fedorov per 10,000 comments of our 8 subreddits (ink);
           bottom, posters with a reliable date per day (red); key events from the timeline
           as dotted verticals at their first publication time (Kyiv).

Day d is drawn on [d, d+1), so a bar sits in the middle of its day and an event at 20:02 sits
near the right edge of its day.

Input : data/analysis/event_study/daily.csv (scripts/reddit/event_study.py),
        data/clean/kartonky_clean.csv, data/context/timeline_v2.xlsx
Output: reports/figures/hw4/timing.png (or $HW4_FIG_DIR)
Usage : python scripts/viz/fig_timing.py
"""
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.transforms as mtransforms
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from theme import BOLD, INK, INK2, MARKER, NB, SLIDE, SURFACE, WIDTH, apply, header, note, save  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
TIMELINE = ROOT / "data" / "context" / "timeline_v2.xlsx"
FIG_NO = 1  # final numbers are set when the report is assembled
TABLET = "#dcc7a1"  # as in fig_slogans.py
START, END = pd.Timestamp("2026-07-10"), pd.Timestamp("2026-07-31")
# (date, pattern in the timeline event, label on the chart, label x offset in days, label y on the Reddit axis)
EVENTS = [
    ("2026-07-15", "не вноситиме кандидатуру Федорова", "15.07, 20:02: звільнення\n(Федорова не вносять\nу новий уряд)", -0.25, 250),
    ("2026-07-18", "розмову з Федоровим і Сирським", "18.07: Зеленський говорить\nз Федоровим і Сирським", 0.25, 268),
    ("2026-07-21", "звільнення Сирського", "21.07: Сирського\nзвільнено", 0.25, 190),
    ("2026-07-23", "Федоров відмовився", "23.07: Федоров\nвідмовляється\nвід інших посад", 0.25, 125),
]
CITY_FROM, CITY_TO = pd.Timestamp("2026-07-16"), pd.Timestamp("2026-07-22")  # timeline is detailed up to 22.07
ARCHIVE_LAUNCH = pd.Timestamp("2026-07-19")  # Kartonky went online on 19.07 (author's README)
SLOGAN = ("Військові немають ні канікул ні ротацій", "плакат, Львів, 18.07\n(орфографію збережено)")  # verbatim, reliable date


def x_of(ts):
    """Days since START as a float, so 15.07 20:02 -> 5.83."""
    return (ts - START) / pd.Timedelta(days=1)


def load():
    d = pd.read_csv(DATA / "analysis" / "event_study" / "daily.csv")
    d = d[(d.group == "all") & (d.event == "dismissal")].copy()
    d["date"] = pd.to_datetime(d.date_local)
    reddit = d[d.date.between(START, END)].set_index("date").rate

    k = pd.read_csv(DATA / "clean" / "kartonky_clean.csv", dtype={"id": str},
                    usecols=["id", "date_local", "date_reliable", "date_source", "possible_reupload"])
    k = k[k.possible_reupload != True]  # noqa: E712
    n_all = len(k)
    r = k[k.date_reliable == True]  # noqa: E712
    n_rel = len(r)
    posters = r.groupby(pd.to_datetime(r.date_local)).size()
    days = pd.date_range(START, END)
    posters = posters.reindex(days, fill_value=0)

    t = pd.read_excel(TIMELINE, sheet_name="timeline", dtype={"date": str, "pub_time": str})
    events = []
    for date, pat, label, dx, y in EVENTS:
        row = t[(t.date == date) & t.event.str.contains(pat, regex=False)]
        assert len(row) == 1, (date, pat, len(row))
        events.append((pd.Timestamp(f"{date} {row.pub_time.iloc[0]}"), label, dx, y))
    n_exif = int((r.date_source == "exif").sum())
    # street intensity from the timeline: distinct cities with a protest report per day (lower bound)
    pr = t[(t["type"] == "протест") & t.city.notna()]
    cities = pr.groupby(pd.to_datetime(pr.date)).city.nunique()
    cities = cities[(cities.index >= CITY_FROM) & (cities.index <= CITY_TO)]
    return reddit, posters, events, n_all, n_rel, n_exif, cities


def timing():
    reddit, posters, events, n_all, n_rel, n_exif, cities = load()
    H = 5.05  # inches; 0.45 in more than before for the row of city counts under the dates
    fig = plt.figure(figsize=(WIDTH, H))
    top = fig.add_axes([0.075, 2.61 / H, 0.9, 1.56 / H])
    bot = fig.add_axes([0.075, 1.37 / H, 0.9, 0.97 / H], sharex=top)
    mid = {d: x_of(d) + 0.5 for d in posters.index}

    # Reddit
    xs = [mid[d] for d in reddit.index]
    top.plot(xs, reddit.values, color=INK, lw=1.8, zorder=3)
    pk = reddit.idxmax()
    top.plot(mid[pk], reddit[pk], "o", ms=3.5, color=INK, zorder=4)
    top.text(mid[pk] - 0.35, reddit[pk], f"16.07: {reddit[pk]:.0f}", fontproperties=BOLD, fontsize=9, color=INK,
             ha="right", va="center", zorder=5, bbox=dict(boxstyle="square,pad=0.08", fc=SURFACE, ec="none"))
    top.set_ylim(0, 310)
    top.set_yticks([0, 100, 200, 300], ["0", "100", "200", "300"])
    top.text(0, 322, f"Reddit: згадок Федорова на 10{NB}тис. коментарів", fontsize=8, color=INK2, ha="left",
             va="bottom")

    # posters
    bot.bar([mid[d] for d in posters.index], posters.values, width=0.72, color=MARKER, lw=0, zorder=3)
    pp = posters.idxmax()
    # the 18.07 peak may partly reflect the archive itself, so it is labelled quietly, not as a finding
    bot.text(mid[pp] - 0.45, posters[pp] - 6, f"18.07: {posters[pp]}", fontsize=9,
             color=INK2, ha="right", va="center", zorder=5, bbox=dict(boxstyle="square,pad=0.08", fc=SURFACE, ec="none"))
    x_arch = x_of(ARCHIVE_LAUNCH)
    bot.axvline(x_arch, color=INK2, lw=0.9, ls=(0, (4, 2)), zorder=4)
    bot.text(x_arch + 0.15, 172, f"{ARCHIVE_LAUNCH:%d.%m}: запуск\nархіву", fontsize=8, color=INK2, ha="left",
             va="center", linespacing=1.15, zorder=5, bbox=dict(boxstyle="square,pad=0.1", fc=SURFACE, ec="none"))
    bot.set_ylim(0, 270)
    bot.set_yticks([0, 100, 200], ["0", "100", "200"])
    bot.text(0, 282, "Вулиця: плакатів з надійною датою на день", fontsize=8, color=INK2, ha="left", va="bottom")
    # one real slogan from the peak day, on a cardboard tablet, tied to the peak bar
    bot.text(14.6, 205, f"«{SLOGAN[0]}»".replace(" ні канікул", "\nні канікул"), fontsize=8.5, fontproperties=BOLD,
             color=INK, ha="left", va="center", linespacing=1.2, zorder=5,
             bbox=dict(boxstyle="round,pad=0.32,rounding_size=0.15", fc=TABLET, ec="none"))
    bot.text(14.7, 150, SLOGAN[1], fontsize=7.5, color=INK2, ha="left", va="top", linespacing=1.15)

    # events across both panels
    for ts, label, dx, y in events:
        x = x_of(ts)
        for ax in (top, bot):
            ax.axvline(x, color=INK2, lw=0.5, alpha=0.7, ls=(0, (1.5, 2)), zorder=0)
        top.text(x + dx, y, label, fontsize=7.5, color=INK2, ha="right" if dx < 0 else "left", va="top",
                 linespacing=1.2, zorder=2, multialignment="right" if dx < 0 else "left",
                 bbox=dict(boxstyle="square,pad=0.12", fc=SURFACE, ec="none"))

    for ax in (top, bot):
        ax.yaxis.grid(True)
        ax.tick_params(axis="y", labelsize=8, colors=INK2)
        ax.spines["left"].set_visible(False)
    top.spines["bottom"].set_visible(False)
    top.tick_params(axis="x", length=0, labelbottom=False)
    bot.set_xlim(0, x_of(END) + 1)
    ticks = pd.date_range(START, END, freq="3D")
    bot.set_xticks([mid[d] for d in ticks], [d.strftime("%d.%m") for d in ticks])

    # row under the dates: cities with protests per day, from the timeline
    row = mtransforms.blended_transform_factory(bot.transData, fig.transFigure)
    y_row = 0.95 / H
    for d, n in cities.items():
        bot.text(mid[d], y_row, str(n), transform=row, fontsize=9.5 if SLIDE else 8, fontproperties=BOLD, color=INK,
                 ha="center", va="center", clip_on=False)
    bot.text(mid[CITY_FROM] - 0.7, y_row, "міст з акціями:", transform=row, fontsize=8.5 if SLIDE else 7.5, color=INK2,
             ha="right", va="center", clip_on=False)

    header(fig, FIG_NO, "Reddit на піку вже 16.07, у перший день акцій",
           "Згадки Федорова на Reddit і плакати з надійною датою за днями, 10–31 липня 2026 року, час київський",
           size=12.5)
    note(fig, f"Reddit: коментарі зі згадкою Федорова на 10{NB}тис. усіх коментарів восьми сабредітів за київську добу.\n"
              f"Плакати: {n_rel} з {n_all:,} мають надійну дату, з них {n_exif} за EXIF, решта за датою акції, яку вказав автор фото.\n".replace(f"{n_all:,}", f"{n_all:,}".replace(",", NB))
              + "EXIF-датовані плакати піку 18.07 не мають, а архів запустили 19.07, тож цей пік може частково відбивати сам архів.\n"
              "Повторні завантаження відкинуто. Пунктир: час першої публікації про подію (хронологія, додаток).\n"
              f"Міст з акціями: різні міста з репортажами про акції в хронології (нижня межа); після {CITY_TO:%d.%m} хронологія неповна.")
    return save(fig, "timing")


if __name__ == "__main__":
    apply()
    print(timing())
