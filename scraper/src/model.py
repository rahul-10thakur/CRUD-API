from decimal import Decimal
import re
from typing import Literal
from pydantic import AwareDatetime, BaseModel, Field, HttpUrl, field_validator


class Book(BaseModel):
    title: str = Field(min_length=1)
    product_url: HttpUrl
    source_page: HttpUrl
    price_text: str
    price_gbp: float = Field(ge=0, allow_inf_nan=False)
    availability_text: str = Field(min_length=1)
    rating_text: Literal["One", "Two", "Three", "Four", "Five"]
    description: str | None
    fetched_at: AwareDatetime

    @field_validator("product_url", "source_page")
    @classmethod
    def sandbox_url(cls, url):
        if url.scheme != "https" or url.host != "books.toscrape.com":
            raise ValueError("expected a secure sandbox URL")
        return url


def normalize(raw):
    price = re.fullmatch(r"£(\d+\.\d{2})", raw["price_text"])
    if not price:
        raise ValueError("expected a GBP price with two decimal places")
    return Book(**raw, price_gbp=Decimal(price[1])).model_dump(mode="json")
