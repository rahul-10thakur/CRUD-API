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

## Outputs and record schema

The first run writes validated records to `output/books.json`, rejected records or failed URLs with reasons to `output/errors.json`, and metrics to `output/run-report.json`. A rerun replaces the JSON files and reuses the cached HTML with its original fetch time. The absolute product URL identifies each book.

| Field | Type | Meaning |
|---|---|---|
| title | string | Product heading |
| product_url | HTTPS URL | Canonical detail page |
| price_text | string | Original GBP price |
| price_gbp | number | Decimal price normalized for comparison |
| availability_text | string | Stock notice from the product section |
| rating_text | enum | One through Five |
| description | string or null | Publisher description when available |
| source_page | HTTPS URL | First catalogue page that linked this book |
| fetched_at | timezone-aware timestamp | When the detail HTML was downloaded |

## Politeness and limitations

Requests are sequential and identify Rahul Thakur with a project link. They start at least 600 ms apart (longer when robots.txt sets a crawl delay). The connect and read timeouts are 8 and 15 seconds. A timeout or server error gets one retry. HTTP 403 and 404 are skipped. Only status 200 is parsed. The cache is excluded from Git.

The catalogue embeds the records in server-rendered HTML, so the scraper uses no browser. A redesign that changes the product selectors may produce validation errors. I prefer an official API when available, collect only the required fields, and respect access rules, login boundaries and paywalls.

## Reproduce the checkpoints

```console
python -m unittest discover -s tests -v
python -m src.main
python -m src.main --include-broken-test
```

The extra URL simulates a missing book locally. It leaves the 60 real records intact and produces one failure in the report. For the clean report, run the normal command again.

## Verified run

The robots check returned HTTP 404 on 2026-12-02T14:54:35.322058+00:00. No robots file found. The clean run produced 60 records. The second run made zero network requests, used 63 cache hits and reproduced the same file byte for byte. The local failure check retained all 60 records and logged one failure.

```json
{
  "started_at": "2026-12-02T14:54:29.945367+00:00",
  "catalogue_pages": 3,
  "discovered": 60,
  "detail_pages": 60,
  "unique_urls": 60,
  "invalid_records": 0,
  "failed_pages": 0,
  "duration_seconds": 43.116,
  "pages_fetched": 63,
  "cache_hits": 0,
  "http_requests": 64,
  "retries": 0,
  "valid_records": 60,
  "robots_result": "HTTP 404 on 2026-12-02T14:54:35.322058+00:00"
}
```

[Three sample records](evidence/books.sample.json) · [Cached run](evidence/cached.json) · [Failure report](evidence/broken.json) · [Recorded error](evidence/broken-errors.json)
