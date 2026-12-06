# Kartonky × Reddit: the street demands, Reddit discusses

Computational Social Science course, NaUKMA Faculty of Informatics, 2026 (lecturer: Andrii Kurochkin).
Team 7: Yaroslav Smakorovskyi (lead), Veronika Kachai, Anton Pihuliak.

On the evening of 15 July 2026 it became known that Mykhailo Fedorov would not stay on as Minister of
Defence; the next morning people went out with cardboard posters ("картонки") in at least twenty
Ukrainian cities. We compare what the street wrote on the posters with what Reddit discussed about the
same event, and when each reacted.

| | |
|---|---|
| Dataset | [Google Drive](https://drive.google.com/drive/folders/1NRU9PwKokynjygS6g7eG3H5h1T4pkA5p), **restricted**: the course lecturer has access, others on request. The Kartonky files link to every poster photo (`image_url`), and the archive author allowed publishing the analysis, not the photos. Contents in the folder's `README.md` and in [Data](#data) below |
| Final report (HW4, Ukrainian, 25 pp.) | [`reports/hw4_report_4_7.pdf`](reports/hw4_report_4_7.pdf) |
| Video pitch (HW2) | [YouTube](https://youtu.be/HenYkfT-hWA) |
| Contribution to the course tool | [reddit-dump-extractor PR #2](https://github.com/SanGreel/reddit-dump-extractor/pull/2): ~2.2× faster, −62% memory, identical output |
| State at each homework | tags [`hw2`](https://github.com/smaknomercy/kartonky-reddit-css/tree/hw2), [`hw3`](https://github.com/smaknomercy/kartonky-reddit-css/tree/hw3), [`hw4`](https://github.com/smaknomercy/kartonky-reddit-css/tree/hw4) |

## Key results

The headline numbers below are recomputed from the analysis outputs in
[`notebooks/04_final_results.ipynb`](notebooks/04_final_results.ipynb); the others come from the reports
of the scripts listed in [Pipeline](#pipeline).

![Main type of statement: posters vs Reddit comments](reports/figures/hw4/rq2_speech.png)

*Main type of statement, share of on-topic texts corrected with the manual annotation, 95% CI. Red: posters, black: Reddit comments. Rows from top: demand, call to action, outrage, support, informing, discussion. The quote is the slogan "Swap prisoners, not Fedorov!" (31 posters in 16 cities). Demand as the main type is 29% of posters; the 43% below counts any demand, including one inside outrage or a call to action. Figures are in Ukrainian, like the reports.*

1. **The street demands, Reddit discusses.** 43% of posters [37; 48] and 7% of Reddit comments [2; 11]
   contain a demand of any kind; by main type of statement, half of the comments are discussion (Cohen's
   w = 0.69 over the main types). Annotators agree poorly on demands in comments (kappa 0.29), so the
   comment share is approximate; the order of magnitude is what matters. The gap holds in each of the
   8 subreddits and under three weightings, and, though smaller and partly explained by who writes, even
   among comments that support Fedorov (25% vs 68% of pro-Fedorov posters, uncorrected LLM shares).
2. **Concrete demands.** Dismiss Syrskyi (14% of posters) and bring Fedorov back (13%); on Reddit neither
   reaches 4%. Within days the street moved from Fedorov (31% of reliably dated posters on 16.07) to
   Syrskyi (22-28% on 17-19.07).
3. **Reddit follows the media.** In both events checked hour by hour (15.07, 18.08) the wave of comments
   started about an hour after the first article (the first hour with at least 20 comments began 57-58 min
   after it; order in time, two events, not proof of cause). The
   dismissal drew an order of magnitude more attention than Fedorov's appointment in January.
4. **The street is more negative.** 68% of posters vs 31-53% of comments by subreddit group (smallest
   gap +15 pp [+1; +28]; annotators agree only moderately on tone, so the direction is the reliable part).
5. **Method.** 19,405 texts labelled by an LLM with one scheme; 600 labelled by two annotators; shares
   corrected for the LLM's systematic errors with prediction-powered inference, 95% bootstrap CIs
   (threads as clusters). A second model family (Gemini 4 Hydrogen), run on the 600 hand-labelled units,
   shows the same direction. The manual check did not support our HW3 tone finding: it rested on
   xlm-roberta, which agrees poorly with people (kappa 0.14 on comments).

![When Reddit and the street reacted](reports/figures/hw4/timing.png)

*10-31 July 2026, Kyiv time. Top: Reddit comments mentioning Fedorov per 10,000 comments of the 8 subreddits. Bottom: posters with a reliable date per day; the row under the dates is the number of cities with protests in the timeline. Dotted lines: the dismissal (15.07, 20:02), Zelensky's talk with Fedorov and Syrskyi (18.07), Syrskyi's dismissal (21.07), Fedorov declines other posts (23.07). The quote is a poster from Lviv, 18.07. The poster peak on 18.07 may partly reflect the archive itself (launched 19.07; EXIF-dated posters show no such peak), so we do not read it as the street's peak.*

Limits: the poster archive is voluntary and only 20% of posters have a reliable date; the 8 subreddits
are not "Ukrainians online", and comments were selected by a Fedorov mention; two hourly events show
order in time, not cause.

## Data

| Source | What | Period | Rows (clean) |
|---|---|---|---|
| [Kartonky](https://kartonky.propellercrew.com) archive, export from the author | protest posters: text, text origin (typed / OCR), self-reported city, dates | uploaded up to 17.08.2026 (protests from 16.07) | 4,448 |
| Reddit, Pushshift-format monthly dumps by RaiderBDev on Academic Torrents ([2026-07](https://academictorrents.com/details/e04a4fda12826ab1d181eef6512b36aca63c70ff), [2026-08](https://academictorrents.com/details/f4848163a5fb650e4b15eee0202858447bca120a)), 8 subreddits | submissions / comments | July-August 2026 | 34,424 / 1,467,671 |
| Reddit baseline, same 8 subreddits | submissions / comments | March-June 2026 | 77,655 / 3,553,738 |
| Reddit before the event (appointment 14.01) | submissions / comments | January-February 2026 | 42,646 / 1,904,585 |
| News: GDELT DOC 2.0 and Ukrainska Pravda headlines | daily series, headlines | 28.06-31.08.2026 | see `scripts/news/README.md` |
| Event timeline (team, from Suspilne, UP and actors' channels) | 180 events with sources and a confidence rule | 14.07-19.08.2026 | 180 |
| Manual annotation | 300 posters + 300 comments, two annotators, 100 + 100 shared | | 600 |
| LLM labels | every unique poster text + every comment mentioning Fedorov (in the text or the thread title) | | 19,405 |

All eight Reddit months (January-August 2026) come from the same series of monthly torrents (RaiderBDev, Academic Torrents; one torrent per month, July and August linked above). The sha256 of every dump is in the dataset folder's `README.md`.

**Subreddits** ([`config/subreddits.txt`](config/subreddits.txt)), chosen by a keyword scan of ~91M
submissions ([scan report](reports/subreddit_scan_report.md)): Ukrainian communities (r/reddit_ukr,
r/RedditUATalks, r/Kyiv), Ukraine-focused in English (r/ukraine, r/UkrainianConflict), international
(r/worldnews, r/europe, r/UkraineRussiaReport).

**Ethics.** Poster photos are never redistributed, and no data files are committed here (notebook outputs show a few sample rows; no Reddit usernames). Cite the archive as:
«Картонки: народна галерея протестних плакатів» [онлайн-архів], автор Артем Сах, 2026,
https://kartonky.propellercrew.com

**License.** The code is under the MIT license (see [`LICENSE`](LICENSE)). It does not cover the data: Reddit content belongs to its authors under Reddit's terms, the Kartonky export is used with the archive author's permission (the analysis may be published, the poster photos may not), and the fonts in `assets/fonts/` are under the SIL Open Font License.

### Where the dataset folder goes

Unpack the Drive folder into `data/` (gitignored):

| Drive | Local |
|---|---|
| `clean/`, `clean_baseline/`, `clean_janfeb/` | `data/clean/`, `data/clean_baseline/`, `data/clean_janfeb/` |
| `raw_filtered/` | `data/reddit_raw/` |
| `kartonky_author_export/` | `data/kartonky_author_export/2026-09-21/` |
| `hw4/labels/*.zip` | `data/labels/` (`annotation_v1/`, `llm_v1/`, `validation_v1/`) |
| `hw4/analysis.zip`, `hw4/sentiment.zip` | `data/analysis/`, `data/sentiment/` |
| `hw4/context/` | `data/context/` |
| `hw4/news/` | `data/news/final/` |

With these in place every analysis and figure step below runs without downloading the Reddit dumps or
calling an LLM.

## Setup

Python 3.10, macOS or Linux.

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

Only for new LLM labelling (step 12) or the xlm-roberta sentiment model (step 11), which are not needed to
reproduce the results: `pip install -r requirements-extra.txt` (torch, transformers, anthropic; several GB).

Only for the steps that start from the raw dumps (HW2 pipeline, steps 3-5 and 7-8):

```bash
brew install zstd ripgrep pv          # Linux: apt install zstd ripgrep pv
git clone -b perf/prefilter-streaming https://github.com/smaknomercy/reddit-dump-extractor tools/reddit-dump-extractor
python3 -m venv tools/reddit-dump-extractor/venv
tools/reddit-dump-extractor/venv/bin/pip install zstandard orjson pandas pyarrow psutil
```

Only for new LLM labelling (step 12): an Anthropic API key in `.env` (`ANTHROPIC_API_KEY=...`, never
committed), or a logged-in `claude` CLI (`--backend cli`), or the Antigravity CLI for Gemini
(`--backend agy`). The sentiment step downloads `cardiffnlp/twitter-xlm-roberta-base-sentiment` from
Hugging Face on first run.

## Pipeline

All commands run from the repository root. Every step writes a log with counts, so each number in the
reports can be traced.

| Step | Code | Output |
|---|---|---|
| 1. Kartonky first pass: own scraper over the site API + photo downloader (local only) | `scripts/kartonky_scraped/` | `data/kartonky_scraped/` |
| 2. Kartonky cleaning of the author's export: one best date per poster (EXIF > event date > upload) with a reliability flag, Kyiv day, cities normalised, possible re-uploads flagged | `scripts/kartonky_author_export/clean_kartonky.py` | `data/clean/kartonky_clean.csv` |
| 3. Subreddit scan of both submission dumps (~91M posts) | `scripts/reddit/run_scan.sh`, `scan_subreddits.py`, `analyze_scan.py` | `data/reddit_scan/scan_report.md` (copied to `reports/subreddit_scan_report.md`) |
| 4. Reddit extraction by subreddit | reddit-dump-extractor (PR #2) | `data/reddit_raw/` |
| 5. Reddit cleaning: Kyiv dates, duplicate ids, flags for removed text / deleted author / AutoModerator (flagged, not dropped) | `scripts/reddit/clean_reddit.py` | `data/clean/reddit_*.csv` |
| 6. Dataset overview (HW2) | `notebooks/01_dataset_overview.ipynb` | `reports/figures/hw2/` |
| 7. Coverage check: sha256 of each dump, Reddit-wide mentions, share inside our 8 | `scripts/reddit/dump_pass.sh`, `coverage.py` | `data/reddit_allsubs/` |
| 8. Extra months (Mar-Jun baseline, Jan-Feb), same extraction and cleaning | `scripts/reddit/baseline_pass.sh` | `data/clean_baseline/`, `data/clean_janfeb/` |
| 9. EDA (HW3) | `notebooks/02_h3_eda_part1.ipynb`, `03_h3_eda_part2.ipynb` | |
| 10. Manual annotation sample and guide | `scripts/labeling/make_annotation_sample.py`, [`prompts/annotation_guide.md`](prompts/annotation_guide.md) | `data/labels/annotation_v1/` |
| 11. Sentiment with xlm-roberta (HW3 tone, kept for the validation) | `scripts/sentiment/` | `data/sentiment/xlmr_v1/` |
| 12. LLM labelling with the annotation scheme; validation against the annotators; error patterns; OCR check | `scripts/labeling/llm_label.py`, `validate.py`, `llm_errors.py`, `ocr_check.py` | `data/labels/llm_v1/`, `data/labels/validation_v1/` |
| 13. RQ2: posters vs comments, raw and corrected (PPI), Simpson check, like-for-like, topics by day and city | `scripts/analysis/` | `data/analysis/rq2_*`, `topics_v1/` |
| 14. RQ1: event study (appointment vs dismissal), hourly waves around two news events | `scripts/reddit/event_study.py`, `h3_hourly.py` | `data/analysis/event_study/`, `h3_events/` |
| 15. News series and the first threads after each event | `scripts/news/` ([README](scripts/news/README.md)) | `data/news/` |
| 16. Event timeline with one confidence rule; timeline vs the archive | `scripts/context/` | `data/context/timeline_v2.xlsx`, `data/analysis/timeline_vs_kartonky/` |
| 17. The 19 August spike: news reaction, not bots | `scripts/spike_0819/` ([README](scripts/spike_0819/README.md)) | `reports/figures/hw4/spike_0819.png` |
| 18. Report figures, one theme (Fixel Text, kraft surface, red = protest days) | `scripts/viz/theme.py`, `fig_*.py` | `reports/figures/hw4/` |
| 19. Final results: every headline number of the report, from the tables above | `notebooks/04_final_results.ipynb` | |

### Reproduce the HW4 results from the dataset folder

```bash
# validation of the labels (kappa, F1, confusion matrices), error patterns, OCR check
python scripts/labeling/validate.py
python scripts/labeling/llm_errors.py
python scripts/labeling/ocr_check.py

# RQ2
python scripts/analysis/rq2_compare.py --scope all
python scripts/analysis/rq2_corrected.py
python scripts/analysis/rq2_simpson.py
python scripts/analysis/rq2_like_for_like.py
python scripts/analysis/topic_dynamics.py

# RQ1 and context
python scripts/reddit/event_study.py
python scripts/reddit/h3_hourly.py
python scripts/context/timeline_v2.py
python scripts/context/timeline_vs_kartonky.py

# sentiment (step 11) is not re-run here: the xlm-roberta scores and the H2 tables used by fig_h2.py
# come from hw4/sentiment.zip (scripts: score_xlmr.py, unit_meta.py, h2_did.py, h2_gap.py, xlmr_vs_llm.py)

# figures (report versions into reports/figures/hw4/; for the slide versions set HW4_SLIDE=1 and
# HW4_FIG_DIR=<another folder>, otherwise they overwrite the report figures)
for f in scripts/viz/fig_*.py; do python "$f"; done

# headline numbers and figures in one place
jupyter nbconvert --to notebook --execute --inplace notebooks/04_final_results.ipynb
```

The LLM labels are in the dataset; to label again (costs money or subscription quota):

```bash
python scripts/labeling/llm_label.py --scope sample --model claude-haiku-5-5 --dry-run   # see the prompt
python scripts/labeling/llm_label.py --scope all --model claude-haiku-5-5 --backend batch --yes
python scripts/labeling/llm_label.py --scope all --model claude-haiku-5-5 --backend batch --collect
```

### Reproduce from the raw Reddit dumps (HW2)

Download the monthly torrents (links in [Data](#data); ~75-80 GB per month) and place them as
`reddit_MM/{submissions,comments}/R{S,C}_2026-MM.zst`. The sha256 of every dump is in the dataset
folder's `README.md`.

```bash
python scripts/kartonky_author_export/clean_kartonky.py

for m in 07 08; do
  scripts/reddit/run_scan.sh reddit_$m/submissions/RS_2026-$m.zst data/reddit_scan/subreddit_hits_2026-$m.csv
done
python scripts/reddit/analyze_scan.py

cd tools/reddit-dump-extractor && source venv/bin/activate
SUBS="$(paste -sd, ../../config/subreddits.txt)"
for m in 07 08; do
  python reddit_zst_filter_zstandard.py ../../reddit_$m --file_filter "^RS_" --value "$SUBS" \
    --output_dir ../../data/reddit_raw
  python reddit_zst_filter_zstandard.py ../../reddit_$m --file_filter "^RC_" --value "$SUBS" \
    --fields "$(paste -sd, ../../config/comment_fields.txt)" --output_dir ../../data/reddit_raw
done
deactivate && cd ../..

python scripts/reddit/clean_reddit.py
scripts/reddit/baseline_pass.sh                    # Mar-Jun -> data/clean_baseline/
scripts/reddit/baseline_pass.sh '0[1-2]' janfeb     # Jan-Feb -> data/clean_janfeb/
```

Then open `notebooks/01_dataset_overview.ipynb` and Run All (`notebooks/_build_notebook.py`
regenerates it from code).

## Team and contributions

- **Yaroslav Smakorovskyi** (lead): research design, Reddit and Kartonky data collection and cleaning,
  annotation scheme and guide, LLM labelling and the correction with the manual annotation, analysis,
  figures, report.
- **Veronika Kachai**: event timeline (180 events in 24 cities with sources and confidence), literature
  review, context of the 16 July conflict, manual annotation (400 texts), HW3 EDA notebook part 2,
  fact-checking.
- **Anton Pihuliak**: news series (Ukrainska Pravda headlines with relevance checks and an archive
  completeness check, GDELT daily series), the 19 August spike, manual annotation (400 texts), HW3 EDA
  notebook part 1, fact-checking.

Claude (Anthropic) helped write analysis and chart code and draft report sections; the research
questions, decisions and conclusions are the team's.

## Repository layout

```
config/                      the 8 subreddits, comment fields kept at extraction
prompts/annotation_guide.md  annotation scheme; also the LLM labelling prompt
scripts/
  common.py                  shared paths, the Fedorov regex, subreddit groups
  kartonky_scraped/          our scraper (site API) + photo downloader
  kartonky_author_export/    cleaning of the author's export
  reddit/                    subreddit scan, cleaning, dump checks, event study, hourly waves
  labeling/                  annotation sample, LLM labelling, validation, error patterns, OCR check
  sentiment/                 xlm-roberta scores and the HW3 tone checks
  analysis/                  RQ2 comparisons and topic dynamics
  context/                   event timeline and its check against the archive
  news/                      GDELT and Ukrainska Pravda series
  spike_0819/                the 19 August spike
  viz/                       chart theme and every report figure
  exploration/               source probes and one-off checks (not part of the pipeline)
notebooks/                   01 dataset overview (HW2), 02-03 EDA (HW3), 04 final results (HW4)
reports/
  figures/                   hw2/ dataset overview; hw3/ notebook 02 output (gitignored); hw4/ report figures
  subreddit_scan_report.md   why these 8 subreddits
  hw4_report_4_7.pdf         the final HW4 report (Ukrainian)
assets/fonts/                Fixel Text by MacPaw (SIL OFL), used in every chart
data/          (gitignored)  everything from the dataset folder, plus local intermediates
reddit_MM/     (gitignored)  monthly dumps
```

The final HW4 report is `reports/hw4_report_4_7.pdf`; earlier homework reports were submitted to the course and are not kept here.
