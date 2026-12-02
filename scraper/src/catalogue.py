from urllib.parse import urljoin, urldefrag, urlsplit
from bs4 import BeautifulSoup
from .fetch import BASE

FIRST = BASE + "/catalogue/page-1.html"


def link(page_url, href):
    url = urldefrag(urljoin(page_url, href)).url
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc != "books.toscrape.com" or not parsed.path.startswith("/catalogue/") or parsed.query:
        raise ValueError("link outside the permitted catalogue")
    return url


def listing(page_url, html):
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
    books = [link(page_url, a["href"]) for a in soup.select("article.product_pod h3 a[href]")]
    if not books:
        raise ValueError("catalogue has no product links")
    more = soup.select_one("li.next a[href]")
    return books, link(page_url, more["href"]) if more else None
