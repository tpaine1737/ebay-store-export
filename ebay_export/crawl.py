"""Walk a seller's whole catalog despite the 10,000-results-per-query limit.

A query is a category plus a price range. If eBay reports more than 10,000 results for
it, the price range is split in half and each half is queried again, until every slice
is small enough to page through completely. The slices do not overlap, so the union is
the full catalog, and the item IDs are deduplicated anyway.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterator

from .api import MAX_PER_QUERY, Api

log = logging.getLogger("ebay_export")
PAGE = 200


@dataclass(frozen=True)
class Slice:
    category: str
    low: float
    high: float | None  # None = no upper bound

    def params(self, seller: str, offset: int = 0, limit: int = PAGE) -> dict:
        price = f"price:[{self.low:.2f}..{'' if self.high is None else f'{self.high:.2f}'}],priceCurrency:USD"
        return {"category_ids": self.category, "filter": f"sellers:{{{seller}}},{price}",
                "limit": limit, "offset": offset}

    def split(self) -> tuple["Slice", "Slice"]:
        high = self.high if self.high is not None else max(self.low * 4, 1000.0)
        mid = round((self.low + high) / 2, 2)
        return Slice(self.category, self.low, mid - 0.01), Slice(self.category, mid, self.high)


def slices(api: Api, seller: str, root: Slice) -> Iterator[tuple[Slice, int]]:
    stack = [root]
    while stack:
        s = stack.pop()
        total = api.search(s.params(seller, limit=1)).get("total", 0)
        if total == 0:
            continue
        if total > MAX_PER_QUERY and (s.high is None or s.high - s.low > 0.02):
            stack.extend(s.split())
            log.info("split %s (%d results)", s, total)
        else:
            yield s, total


def summaries(api: Api, seller: str, categories: list[str], limit: int | None = None) -> Iterator[dict]:
    seen: set[str] = set()
    for cat in categories:
        for s, total in slices(api, seller, Slice(cat, 0.0, None)):
            for offset in range(0, min(total, MAX_PER_QUERY), PAGE):
                page = api.search(s.params(seller, offset)).get("itemSummaries", [])
                for it in page:
                    if it["itemId"] not in seen:
                        seen.add(it["itemId"])
                        yield it
                        if limit and len(seen) >= limit:
                            return
                if len(page) < PAGE:
                    break
