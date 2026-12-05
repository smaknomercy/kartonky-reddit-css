# Two events and link domains (results)

Code: `events_and_domains.py` (and `scripts/exploration/check_0715.py` for the first look at 15 July).
Raw tables: `events_first_threads.csv`, `domains_by_window.csv` in the dataset folder `hw4/news/`.
Publication times of the articles were read by hand from the article pages
(Kyiv time); GDELT time in the scripts is only when GDELT first saw an article.

## 1. Two events

| | E1: 15-16 July | E2: 18-19 August |
|---|---|---|
| Earliest publication in our sources | Kyiv Independent 14:48 ("Zelensky to meet..."); Pravda 15:42 | Pravda 22:03 (full address 22:16); the time of Fedorov's own post is unknown |
| Trigger publications | Pravda 20:02; Kyiv Independent 20:15 | Pravda 22:03; Kyiv Independent 22:23 |
| First thread with the name | 16:41, r/worldnews, kyivindependent.com (38 comments) | 22:27, r/ukraine, kyivindependent.com (386) |
| Threads that carried the wave | 20:45 r/ukraine (240) and 20:59 r/worldnews (265), both Kyiv Independent | 22:27 r/ukraine and 22:29 r/worldnews, both Kyiv Independent |
| First hour with >= 20 Fedorov comments | 15 Jul 21:00 (25; 4 in the hour before) | 18 Aug 23:00 (26; 10 in the hour before) |
| Peak hours | 16 Jul 12:00 (67), 00:00 (47), 20:00 (46) | 18 Aug 23:00 (26), 19 Aug 02:00 (23), 01:00 (20) |

Lag from article to the first Reddit thread linking it (publication time read from the page):

| Article | Published | Thread | Lag |
|---|---|---|---|
| Kyiv Independent, "Zelensky to meet..." | 14:48 | 16:41 r/worldnews | 1 h 53 min |
| X post | 20:13 | 20:15 r/UkrainianConflict | 2 min |
| Kyiv Independent, "set to leave post" | 20:15 | 20:45 r/ukraine; 20:59 r/worldnews | 30 and 44 min |
| Facebook post (farewell) | 21:15 | 21:25 r/UkrainianConflict | 10 min |
| Militarnyi | 21:52 | 22:07 r/UkrainianConflict | 15 min |
| Kyiv Independent, "calls for wartime elections" | 22:23 | 22:27 r/ukraine; 22:29 r/worldnews | 4 and 6 min |

Kyiv Independent times are assumed to be Kyiv time: in UTC the first article would be
later than its thread, which is impossible.

Reading: Reddit follows publications, not rumours (the earlier daytime threads exist
but rarely use the name, so the keyword series does not see them). Among the trigger
publications Pravda is first in both events, ahead of the Kyiv Independent by 13 and
20 minutes (the earliest publication overall on 15 July is the Kyiv Independent's
14:48 article, before the trigger). We only see Pravda headlines and GDELT, so "first"
means first among our sources.

## 2. Link domains of threads about Fedorov

Thread-level shares are inflated for outlets that print the name in the title
(Kyiv Independent, Pravda); the weighted table counts Fedorov comments in threads with
at least 5 of them.

| Domain | 14-22 Jul, threads (163) | 14-22 Jul, weighted (104 threads) | 18-20 Aug, weighted (22 threads) |
|---|---|---|---|
| kyivindependent.com | 16.0% | 26.4% | 44.0% |
| pravda.com.ua | 12.9% | 12.3% | not in top |
| Reddit crossposts, images, video | 22.1% | 19.9% | 24.9% |
| Self posts, no link | 11.7% | 9.1% | 10.5% |
| bbc, kyivpost, ft, tvpworld | 1.8-5.0% each | 2.5-5.0% each | guardian 5.7%, euronews 5.1% |

By group of communities (threads with the name in the title, July): Ukrainian
communities (28 threads) link to no news site (13 self posts, 9 Reddit-internal, 5
YouTube); English Ukraine-focused (88) link mostly to the Kyiv Independent (17) and
Pravda (14); international (47) to the Kyiv Independent (9) and Pravda (7).
August has only 23 threads (22 in the weighted table), so it is descriptive.

Domains are normalised: x.com / xcancel.com, youtu.be / youtube.com are merged;
reddit.com, *.redd.it and /r/... links are one "Reddit-internal" class.

## Limits
- Keyword match on the thread title misses outlets that write "defence minister" without the name.
- The first threads include false matches (e.g. a Hungarian defence minister, 15 Jul 16:35).
- Two events; one fully collected Ukrainian outlet (Pravda, headlines only).