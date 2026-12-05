# 19 August spike

**Question.** Why did Fedorov-related comments jump on 19 August 2026?

**Answer.** The spike is a reaction to Fedorov's video address calling for
elections during the war. It is a real news event, not a collection artifact.

On 19 August Reddit users wrote 231 comments mentioning Fedorov (bots excluded),
91 per 10,000 comments against 22-25 on 17-18 August, while total comment volume
stayed flat (25,356 comments vs 22,809 the day before). The wave started on the
evening of 18 August: the first threads appeared at 22:27 Kyiv time in r/ukraine
and r/worldnews, and 104 comments mentioning Fedorov were written between 22:00
and 04:00, 36 of them before midnight (dated 18 August). A second, smaller wave at
17:00-18:00 on 19 August follows a thread about Fedorov's possible US visit. Five
threads carry 51% of the day's Fedorov comments and r/worldnews 41%; Ukrainian
communities give 13%.

Ukrainian and English-language news and Reddit moved within minutes of each other.
Ukrainska Pravda published Fedorov's call for elections at 22:03 Kyiv time on
18 August (full text of the address at 22:16). The Kyiv Independent published its
article at 22:23, and the first two Reddit threads, in r/ukraine (22:27) and
r/worldnews (22:29), both link to it: they appeared 4 minutes after the Kyiv
Independent and 24 minutes after Pravda. The first hour with at least 20 Fedorov
comments is 23:00 (26 comments, against 10 in the hour before). We do not know when
Fedorov himself posted the address, and other outlets may have been earlier: we only
have Pravda headlines and GDELT, whose time is when GDELT first saw an article.
Because the event falls before midnight, calendar-day counts split it: Pravda has
5 Fedorov headlines on 18 August and 2 on 19 August. GDELT's daily series (UTC days)
shows the same rise, from 34 articles on 17 August to 104 and 130 on 18 and 19 August
(2.3% of Ukrainian-source articles on 17 August, 4.9% and 7.4% on the next two days).
Earlier on 18 August, GDELT first saw headlines (around 20:15-20:45) reporting that
Zelensky had submitted Yevhen Khmara as defence-minister candidate; this drew almost
no Reddit reaction (8 comments mentioning Khmara or Sybiha on 18 and on 19 August).

**Who wrote.** 166 authors wrote the 231 comments (1.4 per author). 11.4% made
their first comment in our July-August data that day (6-12% on 16-21 August).
The five most active authors wrote 11.7% of the comments, the most active one 8,
a mix of quoted news and replies. No sign of bot behaviour. "New" means first seen
in our data, not a new account.

**Not a collection artifact.** No duplicate comment ids in 16-22 August, at most
2 Fedorov comments per minute, only 2 repeated texts (quotes), and stable subreddit
shares (r/worldnews 52.9% on 19 August vs 51.5% the day before).

**Limits.**
- 231 is a lower bound: in the largest thread only 43 of 388 comments (11%) use
  the name, the rest do not.
- The name regex also catches other Fedorovs (the Zaporizhzhia governor): under 1%
  on Reddit by a heuristic check, but more in GDELT, whose 19 August count of 130
  articles is inflated by headlines about Zaporizhzhia shelling.
- GDELT is searched in English via machine translation, and its days are UTC.
- GDELT times are when GDELT first saw an article, not the publication time;
  Pravda times are the publication times shown on its archive page.
- Pravda counts are matches in headlines only.
- Kyiv-date counting splits the event across 18 and 19 August.

## Reproduction

From the repo root, in this order (needs `data/clean/`; the GDELT panel uses the full GDELT pull
`data/news/news_articles_gdelt.csv` if it exists, otherwise the GDELT rows of
`data/news/final/news_articles.csv` from the dataset folder):

1. `python scripts/spike_0819/01_extract_and_top_threads.py`: comments of 16-22 August -> `data/interim/`
2. `python scripts/spike_0819/02_authors_and_artifacts.py`: authors, duplicates, per-minute rate
3. `python scripts/spike_0819/03_figure_and_threads.py`: `reports/figures/hw4/spike_0819.png`, `threads_top5.md`
4. `python scripts/spike_0819/04_noise_checks.py`: namesakes and GDELT titles before the first thread
