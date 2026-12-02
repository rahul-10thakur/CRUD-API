"""Collect the first three catalogue pages. Run from the scraper directory."""
import argparse
import json
from pathlib import Path
from time import monotonic
from .catalogue import FIRST, listing
from .detail import raw_book
from .fetch import BASE, Fetcher, FetchProblem, save_json, timestamp
from .model import normalize

BROKEN = BASE + "/catalogue/local-failure-check/index.html"


def run(cache, out, broken=False):
    fetch = Fetcher(cache)
    started = monotonic()
    report = dict(started_at=timestamp(), catalogue_pages=0, discovered=0, detail_pages=0,
                  unique_urls=0, invalid_records=0, failed_pages=0)
    books, errors, urls, visited = [], [], {}, set()

    def problem(url, exc, kind):
        errors.append({"url": url, "reason": str(exc), "kind": kind})
        report["invalid_records" if kind == "record" else "failed_pages"] += 1

    try:
        fetch.classify()
        page = FIRST
        for number in range(1, 4):
            if not page or page in visited:
                problem(page, "missing or repeated next page", "catalogue")
                break
            visited.add(page)
            try:
                html, _ = fetch.page(page, f"catalogue-page-{number}.html")
                found, following = listing(page, html)
            except (FetchProblem, ValueError) as exc:
                problem(page, exc, "catalogue")
                break
            report["catalogue_pages"] += 1
            report["discovered"] += len(found)
            for url in found:
                urls.setdefault(url, page)
            page = following
        report["unique_urls"] = len(urls)
        if broken:
            urls[BROKEN] = FIRST
        for url, source in urls.items():
            try:
                if broken and url == BROKEN:
                    raise FetchProblem("simulated missing page; no HTTP request sent")
                html, stamp = fetch.page(url)
            except FetchProblem as exc:
                problem(url, exc, "fetch")
                continue
            report["detail_pages"] += 1
            try:
                raw = raw_book(html, url, source, stamp)
                record = normalize(raw)
            except ValueError as exc:
                problem(url, exc, "record")
                errors[-1]["source_page"] = source
                continue
            if not books:
                print(json.dumps(raw, ensure_ascii=True))
            books.append(record)
    except FetchProblem as exc:
        problem(BASE + "/robots.txt", exc, "classification")
    finally:
        fetch.http.close()
    report.update(duration_seconds=round(monotonic() - started, 3),
                  pages_fetched=fetch.pages_fetched, cache_hits=fetch.cache_hits,
                  http_requests=fetch.requests, retries=fetch.retries,
                  valid_records=len(books), robots_result=fetch.robots_result)
    for name, data in (("books", books), ("errors", errors), ("run-report", report)):
        save_json(out / (name + ".json"), data)
    print(" ".join(f"{k}={v}" for k, v in report.items()))
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--include-broken-test", action="store_true")
    parser.add_argument("--cache", type=Path, default=Path("cache"))
    parser.add_argument("--output", type=Path, default=Path("output"))
    args = parser.parse_args()
    result = run(args.cache, args.output, args.include_broken_test)
    complete = (result["catalogue_pages"] == 3 and result["unique_urls"] == 60
                and result["valid_records"] == 60 and result["invalid_records"] == 0
                and result["failed_pages"] == int(args.include_broken_test))
    raise SystemExit(0 if complete else 1)
