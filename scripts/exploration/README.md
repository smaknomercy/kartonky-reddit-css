# Exploration and one-off checks

Kept for transparency: these scripts were used to choose sources and to check single facts quoted in the
results files. They are not part of the pipeline in the main README and write only to `data/` (not committed).

| Script | What it was for |
|---|---|
| `kartonky_probe.py` | first look at the Kartonky site API before writing the scraper (`scripts/kartonky_scraped/`) |
| `gdelt_probe.py`, `gdelt_probe2.py` | which GDELT DOC 2.0 modes work for July-August 2026; `artlist` dates, retries after rate limits |
| `probe_sites.py`, `probe_sites2.py`, `probe_sites3.py` | Ukrainska Pravda and Suspilne: robots.txt, day archives, RSS, sitemaps, page markup (Pravda chosen, Suspilne dropped: see `scripts/news/README.md`) |
| `check_0715.py` | when Pravda and Reddit first reacted around 15-16 July (`scripts/news/results_events_domains.md`) |
| `check_pravda_page.py` | is a Pravda day page complete: offline checks on saved pages and one look at the sitemap (`scripts/news/results_pravda_checks.md`) |

Run from the repo root, e.g. `python scripts/exploration/check_pravda_page.py`.
