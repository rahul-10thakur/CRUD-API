"""Sequential, rate-limited HTTP and a per-run cache snapshot."""
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from time import monotonic, sleep
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
import json
from uuid import uuid4

import requests

BASE = "https://books.toscrape.com"
AGENT = "RahulThakur-FlyRank-A9/1.0 (+https://github.com/rahul-10thakur/CRUD-API)"
ROBOTS = BASE + "/robots.txt"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    try:
        temp.write_bytes(data)
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def save_json(path, value):
    write(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


class FetchProblem(Exception):
    pass


class Fetcher:
    def __init__(self, cache):
        self.cache = Path(cache)
        self.http = requests.Session()
        self.http.headers["User-Agent"] = AGENT
        self.last = 0
        self.delay = 0.6
        self.pages_fetched = self.cache_hits = self.requests = self.retries = 0
        self.rules = RobotFileParser()
        self.robots_result = "unchecked"

    def request(self, url):
        for attempt in range(2):
            sleep(max(0, self.last + self.delay - monotonic()))
            self.last = monotonic()
            self.requests += 1
            try:
                response = self.http.get(url, timeout=(8, 15), allow_redirects=False)
                if response.status_code < 500 or attempt:
                    return response
            except requests.Timeout as exc:
                if attempt:
                    raise FetchProblem("request timed out twice") from exc
            except requests.RequestException as exc:
                raise FetchProblem(type(exc).__name__) from exc
            self.retries += 1
        raise AssertionError("unreachable")

    def classify(self):
        file = self.cache / "robots.json"
        if file.is_file():
            snap = json.loads(file.read_text(encoding="utf-8"))
        else:
            response = self.request(ROBOTS)
            if response.status_code not in (200, 404, 410):
                raise FetchProblem(f"robots check HTTP {response.status_code}; collection stopped")
            snap = {"status": response.status_code, "body": response.text if response.ok else "",
                    "checked_at": timestamp()}
            save_json(file, snap)
        self.robots_result = f"HTTP {snap['status']} on {snap['checked_at']}"
        self.rules.parse(snap["body"].splitlines())
        self.delay = max(self.delay, self.rules.crawl_delay(AGENT) or 0)
        return snap

    def page(self, url, name=None):
        parts = urlsplit(url)
        if (parts.scheme, parts.netloc) != ("https", "books.toscrape.com") or not parts.path.startswith("/catalogue/"):
            raise FetchProblem("URL outside the approved catalogue")
        if not self.rules.can_fetch(AGENT, url):
            raise FetchProblem("disallowed by robots.txt")
        file = self.cache / (name or sha256(url.encode()).hexdigest() + ".html")
        meta = file.with_suffix(".json")
        if file.is_file() and meta.is_file():
            data = file.read_bytes()
            stamp = json.loads(meta.read_text(encoding="utf-8"))
            if stamp["url"] == url and stamp["sha256"] == sha256(data).hexdigest():
                self.cache_hits += 1
                print("CACHE HIT", len(data), url)
                return data, stamp["fetched_at"]
        response = self.request(url)
        if response.status_code != 200:
            raise FetchProblem(f"HTTP {response.status_code}")
        data, fetched_at = response.content, timestamp()
        write(file, data)
        save_json(meta, {"url": url, "fetched_at": fetched_at, "sha256": sha256(data).hexdigest()})
        self.pages_fetched += 1
        print("FETCH", len(data), url)
        return data, fetched_at
