# Ukrainska Pravda: page completeness and relevance

Code: `scripts/exploration/check_pravda_page.py`, `pravda_relevance.py`. Offline, on cached HTML (65 day pages).

## Pagination
Checked 17 Jul (160 items), 2 Aug (77), 19 Aug (129):
- The pagination block has no links (it is a date picker); no load-more or `?page=` traces in the HTML.
- The JSON-LD item list has the same length as the visible list.
- Items per hour are smooth, 00:00-23:59 on all three days; no flat cut-off.
- `sitemap.xml` lists four files, none per day, so an independent count was not possible.
Conclusion: no sign of truncation, but completeness is not proven.
The lowest days (75-77 items) are Sundays (2 and 9 Aug); weekdays have 130-190.

## The day page is not only news
Only 42.3% of items are `pravda.com.ua/news`; the rest is Evropeiska Pravda (11.7%),
Champion (10.4%), Zhyttia Pravda (11.2% with culture), Ekonomichna Pravda and Mezha.
Main news per day: min 36, median 58, max 77. So there are two denominators:
`pravda_*_rel` (all page items) and `pravda_main_*_rel` (main news only).
Shares, % (all items / main news only) for Fedorov: 16 Jul 12.7 / 24.2, 17 Jul 3.1 / 7.6,
18 Jul 5.4 / 9.1, 21 Jul 4.3 / 11.3, 18 Aug 3.5 / 6.9, 19 Aug 1.6 / 1.6.

## Relevance
- Protest keywords: 54 headlines, 33 relevant after manual review (21 foreign or unrelated, 39%).
  The review file is `pravda_protest_review.csv` (dataset folder `hw4/news/`).
- Fedorov keywords: 121 headlines, all 121 relevant (no Ivan Fedorov found).
- `topic` is `fedorov`, `protest` or `both`.
- Protest series stay small (0-4 headlines per day in main news): use rolling means.