from bs4 import BeautifulSoup

RATINGS = ("One", "Two", "Three", "Four", "Five")


def raw_book(html, url, source, when):
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
    product = soup.select_one("article.product_page")
    if product is None:
        raise ValueError("missing product article")
    def field(selector):
        node = product.select_one(selector)
        if node is None or not node.get_text(strip=True):
            raise ValueError("missing " + selector)
        return " ".join(node.stripped_strings)
    rating = product.select_one(".product_main .star-rating")
    description = product.select_one("#product_description + p")
    return {
        "title": field(".product_main h1"), "product_url": url,
        "price_text": field(".product_main .price_color"),
        "availability_text": field(".product_main .availability"),
        "rating_text": next((r for r in RATINGS if rating and r in rating.get("class", [])), ""),
        "description": description.get_text(" ", strip=True) or None if description else None,
        "source_page": source, "fetched_at": when,
    }
