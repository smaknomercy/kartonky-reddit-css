"""Constants shared across the pipeline: repository paths, the Fedorov regex and the subreddit groups.

Scripts in scripts/<step>/ import it with
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from common import FEDOROV, SUB_GROUP
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
CLEAN = DATA / "clean"

# Fedorov, but not Fedorovych / Fedorovich / Fedorovka; the same pattern is used in scripts/reddit/dump_pass.py
# (kept separate there because it runs inside the streaming shell pass)
FEDOROV = r"fedorov(?!k|i?ch|ych)|ф[её]доров(?!к|ич)"

# Subreddit -> group: Ukrainian communities, Ukraine-focused in English, international
SUB_GROUP = {
    "reddit_ukr": "ua", "RedditUATalks": "ua", "Kyiv": "ua",
    "ukraine": "ua_en", "UkrainianConflict": "ua_en",
    "worldnews": "intl", "europe": "intl", "UkraineRussiaReport": "intl",
}
