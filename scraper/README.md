# The Polite Scraper

**Rahul Thakur · FlyRank Backend · Week 5, Assignment A9**

## Target classification

[ToScrape](https://toscrape.com/) identifies Books to Scrape as a fictional bookstore built for scraping practice. The pipeline reads three catalogue pages and their linked book details. It collects public product metadata. Before the first fetch it checks the sandbox’s robots.txt and records the HTTP result. Subsequent runs in the same working cache reuse that snapshot. Delete the cache to begin a fresh collection.

I will not reuse this code on another site without checking its rules and terms first.

## Run

Python 3.10 or later. Open a terminal in the scraper folder and install the dependencies once:

```console
python -m pip install -r requirements.txt
```

```console
python -m src.main
```
