# News series (H3)

Daily Ukrainian news series, 28 June - 31 August 2026, from two sources:
GDELT and Ukrainska Pravda (UP). Built to be compared with the Reddit and poster series.

## Output (`data/news/final/`, not in the repo; shared in the dataset folder `hw4/news/`)
- `news_daily.csv`: `date, source, n_total, n_match, share` (`share = n_match / n_total`).
  `source` is one of `gdelt_fedorov`, `gdelt_protest`, `pravda_fedorov`, `pravda_protest`
  (raw keyword match) and, after `pravda_relevance.py`, `pravda_fedorov_rel`, `pravda_protest_rel`
  (relevant headlines, share of all page items) and `pravda_main_fedorov_rel`,
  `pravda_main_protest_rel` (share of pravda.com.ua/news only), see below.
- `news_articles.csv`: `date, time, source, title, url, is_relevant, topic, section`. A sample of
  headlines for labelling events on charts, not a complete list (see limits). The last three
  columns are described at the end of this file.

## Sources and how counts are made
| | GDELT | Ukrainska Pravda |
|---|---|---|
| Access | DOC 2.0 API: `timelinevolraw` (daily counts), `artlist` (titles) | archive pages `/news/date_DDMMYYYY/` |
| Day | UTC (UTC day D = 03:00 on D to 03:00 on D+1 Kyiv time) | Kyiv |
| `n_total` | all Ukrainian-source articles (`sourcecountry:UP`, Ukrainian or English) | all headlines on that day's page |
| `n_match` | GDELT's own search, English keywords | our regex on the headline only |

Keywords are the same as for Reddit:
- fedorov: `fedorov|федоров`
- protest: `protest|rally|демонстрац|протест|мітинг|митинг|картонк|cardboard`

GDELT queries: `fedorov sourcecountry:UP` and `(protest OR rally OR cardboard) sourcecountry:UP`
(GDELT searches machine-translated English). The `norm` field of the timeline is the global
GDELT volume and is not used.

## Reproduction (run from the repo root, in this order)
1. `scripts/news/gdelt_daily.py`: raw GDELT timelines (fedorov, protest, denominator)
2. `scripts/news/gdelt_to_daily.py`: `news_daily_gdelt.csv`
3. `scripts/news/gdelt_articles.py` and `scripts/news/gdelt_fill_missing.py`: `news_articles_gdelt_full.csv`
4. `scripts/news/pravda_scrape.py`: day pages -> `news_daily_pravda.csv`, `news_articles_pravda*.csv`
5. `scripts/news/finalize_news.py`: merges everything into `data/news/final/`
6. `scripts/news/pravda_relevance.py`, then `python scripts/news/fix_gdelt_relevance.py data/news/final/news_articles.csv`:
   relevance columns (see the end of this file); `pravda_relevance.py` needs the cached Pravda pages and the manual
   review file `pravda_protest_review.csv` (dataset folder `hw4/news/`; put it in `data/news/`)
7. `scripts/news/events_and_domains.py`: first threads after each event and link domains

Exploration scripts used to choose sources (GDELT queries, site probing) and the one-off checks quoted in
`results_*.md` are in `scripts/exploration/`. All output goes to `data/news/` (not committed).

## Limits
- **Days differ.** GDELT days are UTC, UP days are Kyiv, so events near midnight fall on
  different days. Compare the series on a shared hourly axis where possible.
- **Levels are not comparable, shapes are.** GDELT matching is done on GDELT's side and its
  scope is unknown; UP counts headlines only. Compare dynamics, not levels.
- **GDELT gap.** 1-4 July are missing from the API response. We did not verify whether this is a
  GDELT gap or a rate-limit artefact (the check got HTTP 429). UP covers these days.
- **`artlist` is incomplete.** A request returns at most 250 articles, so 16-17 July are truncated;
  14 July was collected without a refill; the window tails of 23 July and 22 August were removed.
  `artlist` counts differ from `timeline`, so `n_match` always comes from the timeline.
- **Namesakes.** GDELT includes articles about other Fedorovs (e.g. the Zaporizhzhia governor Ivan Fedorov);
  19 August (130 articles) is inflated. A heuristic check in UP headlines found none.
- **Small numbers.** UP has 0-19 Fedorov headlines per day and at most 4 protest headlines.
  Daily shares are noisy; use 3-7 day rolling means.
- **Time.** GDELT time is when GDELT first saw the article; UP time is the publication time
  shown on the archive page (assumed).
- **Suspilne not used.** `robots.txt` disallows `/rss*` and `/newsfeed`; its sitemaps have no titles
  or publication dates (only slugs and `lastmod`) and ~50 URLs per day, so no share can be computed.
  During probing one request to `/rss/all.rss` was made before we read `robots.txt`; the response was not used.
- **Politeness.** Own User-Agent naming the course project, 5 s pause between requests, only archive pages and headlines,
  no article texts stored.

## Columns added to news_articles.csv
- `is_relevant`: for Pravda, manual check of protest-only headlines (21 of 54 were
  foreign or unrelated); Fedorov headlines are relevant unless about Ivan Fedorov (none found).
  For GDELT rows it is only a title heuristic (name in the title; not Ivan or Denys Fedorov,
  no Zaporizhzhia; recomputed by `fix_gdelt_relevance.py`);
  GDELT also matches on article text, so do not use it as a filter.
- `topic`: `fedorov`, `protest` or `both` (the headline has both keyword groups).
- `section`: Pravda site section (see below).

## Two denominators for Pravda
The Pravda day page lists not only pravda.com.ua/news (42% of items, median 58 per day)
but also Evropeiska Pravda, Ekonomichna Pravda, Champion, Zhyttia Pravda and Mezha.
`pravda_*_rel`: share of all page items. `pravda_main_*_rel`: share of pravda.com.ua/news only.
Example, 16 July: 12.7% vs 24.2%. No pagination was found (the pagination block is only a
calendar, items run 00:00-23:59 on the three days checked); this is not proof of completeness.