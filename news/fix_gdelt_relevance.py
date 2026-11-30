"""Recompute `is_relevant` for GDELT rows of news_articles.csv with the fixed namesake filter.

The first version of the filter (pravda_relevance.py) matched bare "іван" / "денис", which also hit
"несподіванка" and "Денисенко", so 8 headlines about Mykhailo Fedorov were marked not relevant.
pravda_relevance.py itself needs the cached Pravda HTML; GDELT relevance depends on the title only,
so it can be recomputed here without the cache. Pravda rows are not touched.

Usage (from the repo root):
  python news/fix_gdelt_relevance.py ../team/team_outputs_2/news/news_articles.csv
The file is overwritten; changed rows are printed.
"""
import re
import sys
from pathlib import Path

import pandas as pd

FEDOROV = re.compile(r"fedorov|федоров", re.I)
GDELT_NOISE = re.compile(r"іван федоров|иван федоров|ivan fedorov|денис федоров|запоріж|запорож|zaporizh", re.I)

path = Path(sys.argv[1])
arts = pd.read_csv(path)
g = ~arts["source"].eq("pravda")
title = arts.loc[g, "title"].fillna("")
new = title.str.contains(FEDOROV) & ~title.str.contains(GDELT_NOISE)
old = arts.loc[g, "is_relevant"].astype(str).str.lower().eq("true")

changed = new.index[new != old]
pd.set_option("display.width", 200)
pd.set_option("display.max_colwidth", 100)
print(f"GDELT rows: {int(g.sum())} | changed: {len(changed)}")
print(arts.loc[changed, ["date", "source", "title"]].assign(old=old[changed], new=new[changed]).to_string())

arts.loc[g, "is_relevant"] = new
arts.to_csv(path, index=False)
print("relevant GDELT rows:", int(new.sum()), "| saved", path)
