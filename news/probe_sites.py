"""Probe Ukrainska Pravda and Suspilne: robots.txt, date archive, RSS. Few requests, polite pauses."""
import time

import requests

HEADERS = {"User-Agent": "KMA-CSS-student-project (course homework; contact: example@domain)"}

SITES = {
    "pravda": {
        "robots": "https://www.pravda.com.ua/robots.txt",
        "tests": [
            "https://www.pravda.com.ua/news/date_17072026/",
            "https://www.pravda.com.ua/news/date_19082026/",
            "https://www.pravda.com.ua/rss/",
        ],
    },
    "suspilne": {
        "robots": "https://suspilne.media/robots.txt",
        "tests": [
            "https://suspilne.media/latest/",
            "https://suspilne.media/rss/all.rss",
        ],
    },
}

for name, cfg in SITES.items():
    print(f"\n######## {name} ########")
    r = requests.get(cfg["robots"], headers=HEADERS, timeout=30)
    print("robots.txt HTTP", r.status_code)
    print(r.text[:1500])
    for url in cfg["tests"]:
        time.sleep(5)
        try:
            t = requests.get(url, headers=HEADERS, timeout=30)
            print(f"\n{url}\n  HTTP {t.status_code}, {len(t.text)} chars, "
                  f"content-type: {t.headers.get('content-type')}")
            print("  start:", t.text[:200].replace("\n", " "))
        except requests.RequestException as e:
            print(f"\n{url}\n  ERROR {e}")