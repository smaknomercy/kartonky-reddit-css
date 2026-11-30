"""
Timeline vs the Kartonky archive: which cities and days with protests are in both, in one only.

Archive side: posters with a reliable date (date_reliable), located in Ukraine, 14.07-31.08.2026,
counted by city_norm x date_local. Timeline side: rows of type `протест` in timeline_v2.xlsx
(one row per city per report; a city can have two reports a day).
Both sides are incomplete: the timeline relies on Suspilne regional reports, the archive on what
people uploaded and on the 21% of posters whose date is reliable. So "archive only" and
"timeline only" are coverage gaps, not errors.

Input : data/clean/kartonky_clean.csv, ../team/team_outputs_2/context/timeline_v2.xlsx
Output: data/analysis/timeline_vs_kartonky/{city_day.csv, by_city.csv, by_day.csv, report.md}
Usage : python scripts/context/timeline_vs_kartonky.py
"""
import argparse
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
CTX = ROOT.parent / "team" / "team_outputs_2" / "context"
START, END = "2026-07-14", "2026-08-31"


def md(df, index=True):
    """Markdown pipe table without the tabulate dependency."""
    d = df.reset_index() if index else df
    head = "| " + " | ".join(map(str, d.columns)) + " |"
    rule = "|" + "---|" * len(d.columns)
    rows = ["| " + " | ".join(map(str, r)) + " |" for r in d.itertuples(index=False)]
    return "\n".join([head, rule] + rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timeline", type=Path, default=CTX / "timeline_v2.xlsx")
    ap.add_argument("--out", type=Path, default=DATA / "analysis" / "timeline_vs_kartonky")
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)

    k = pd.read_csv(DATA / "clean" / "kartonky_clean.csv",
                    usecols=["city_norm", "location_group", "date_local", "date_reliable"])
    k = k[(k["date_reliable"] == True) & (k["location_group"] == "Україна")  # noqa: E712
          & k["date_local"].between(START, END)]
    arch = k.groupby(["city_norm", "date_local"]).size().rename("posters").reset_index()
    arch = arch.rename(columns={"city_norm": "city", "date_local": "date"})

    t = pd.read_excel(args.timeline, sheet_name="timeline", dtype={"date": str})
    t = t[(t["type"] == "протест") & t["city"].notna()]
    tl = t.groupby(["city", "date"]).size().rename("reports").reset_index()

    cd = arch.merge(tl, on=["city", "date"], how="outer").fillna({"posters": 0, "reports": 0})
    cd[["posters", "reports"]] = cd[["posters", "reports"]].astype(int)
    cd["where"] = "both"
    cd.loc[cd["reports"] == 0, "where"] = "archive only"
    cd.loc[cd["posters"] == 0, "where"] = "timeline only"
    cd = cd.sort_values(["date", "city"])
    cd.to_csv(args.out / "city_day.csv", index=False)

    bc = cd.groupby("city").agg(
        archive_days=("posters", lambda s: int((s > 0).sum())),
        timeline_days=("reports", lambda s: int((s > 0).sum())),
        both_days=("where", lambda s: int((s == "both").sum())),
        posters=("posters", "sum"),
    ).sort_values("posters", ascending=False)
    bc.to_csv(args.out / "by_city.csv")

    bd = cd.groupby("date").agg(
        archive_cities=("posters", lambda s: int((s > 0).sum())),
        timeline_cities=("reports", lambda s: int((s > 0).sum())),
        both_cities=("where", lambda s: int((s == "both").sum())),
        posters=("posters", "sum"),
    )
    bd.to_csv(args.out / "by_day.csv")

    n = cd["where"].value_counts()
    posters_in_both = int(cd.loc[cd["where"] == "both", "posters"].sum())
    lines = [
        "# Timeline vs Kartonky archive",
        "",
        f"Posters with a reliable date in Ukraine, {START}..{END}: {int(arch['posters'].sum())} "
        f"in {arch['city'].nunique()} cities; timeline protest rows: {len(t)} in {tl['city'].nunique()} cities.",
        "",
        f"City-days: both {n.get('both', 0)}, archive only {n.get('archive only', 0)}, "
        f"timeline only {n.get('timeline only', 0)}.",
        f"Posters on city-days that are also in the timeline: {posters_in_both} "
        f"({posters_in_both / max(int(arch['posters'].sum()), 1):.0%}).",
        "",
        "## By day",
        "",
        md(bd),
        "",
        "## By city",
        "",
        md(bc),
        "",
        "## Archive only (city-days with dated posters and no timeline report)",
        "",
        md(cd[cd["where"] == "archive only"][["date", "city", "posters"]], index=False),
    ]
    (args.out / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[:8]))
    print("\nby day:\n", bd.to_string())
    print("\nsaved", args.out)


if __name__ == "__main__":
    main()
