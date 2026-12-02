import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from src.catalogue import FIRST, link, listing
from src.detail import raw_book
from src.fetch import Fetcher, FetchProblem
from src.model import normalize

URL = link(FIRST, "fixture/index.html")
HTML = b"""<article class="product_page"><section class="product_main"><h1>Fixture</h1>
<span class="price_color">&#163;10.50</span><p class="availability">In stock</p>
<p class="star-rating Two"></p></section></article>"""


class ScraperTests(unittest.TestCase):
    def raw(self):
        return raw_book(HTML, URL, FIRST, "2026-01-01T00:00:00Z")

    def test_price(self):
        self.assertEqual(normalize(self.raw())["price_gbp"], 10.5)

    def test_relative_url(self):
        self.assertEqual(link(FIRST, "fixture/index.html#part"), URL)
        with self.assertRaises(ValueError):
            link(FIRST, "https://example.org/catalogue/test")

    def test_description(self):
        self.assertIsNone(self.raw()["description"])

    def test_malformed(self):
        with self.assertRaises(ValueError):
            raw_book(b"<h1>out of scope</h1>", URL, FIRST, "")
        with self.assertRaises(ValueError):
            normalize(dict(self.raw(), price_text="free"))

    def test_next_link(self):
        html = b'<article class="product_pod"><h3><a href="fixture/index.html">a</a></h3></article><li class="next"><a href="page-2.html">next</a></li>'
        self.assertEqual(listing(FIRST, html), ([URL], link(FIRST, "page-2.html")))

    @patch("src.fetch.sleep")
    def test_retry_only_timeout_or_server_error(self, _sleep):
        import requests
        with TemporaryDirectory() as cache:
            f = Fetcher(cache)
            for status in (403, 404):
                f.http.get = Mock(return_value=Mock(status_code=status))
                self.assertEqual(f.request(URL).status_code, status)
                f.http.get.assert_called_once()
            for first in (requests.Timeout(), Mock(status_code=503)):
                f.http.get = Mock(side_effect=[first, Mock(status_code=200)])
                self.assertEqual(f.request(URL).status_code, 200)
                self.assertEqual(f.http.get.call_count, 2)
            f.http.close()

    def test_duplicate_urls_and_broken_page(self):
        from src.main import run
        from src.fetch import BASE
        import json
        catalogue = b'<article class="product_pod"><h3><a href="fixture/index.html">a</a></h3></article>'
        def cached_page(_self, url, name=None):
            next_page = {FIRST: "page-2.html", link(FIRST,"page-2.html"): "page-3.html"}
            more = f'<li class="next"><a href="{next_page[url]}">next</a></li>'.encode() if url in next_page else b""
            return (catalogue + more if name else HTML), "2026-01-01T00:00:00Z"
        with TemporaryDirectory() as tmp, patch.object(Fetcher,"classify"), patch.object(Fetcher,"page",cached_page):
            report = run(tmp,Path(tmp),True)
            self.assertEqual((report["discovered"],report["unique_urls"],report["valid_records"],report["failed_pages"]),(3,1,1,1))
            self.assertIn("simulated",json.loads((Path(tmp)/"errors.json").read_text())[0]["reason"])
