"""Thin client for the two Browse API calls we need.

search    item_summary/search, at most 200 per page and 10,000 results per query
details   item/?item_ids=..., up to 20 items per call, returns brand, MPN, aspects and sold quantity
"""
from __future__ import annotations

import time
from typing import Protocol

MAX_PER_QUERY = 10_000


class Api(Protocol):
    def search(self, params: dict) -> dict: ...
    def items(self, item_ids: list[str]) -> list[dict]: ...
    def group(self, group_id: str) -> list[dict]: ...


class Browse:
    BASE = "https://api.ebay.com/buy/browse/v1"

    def __init__(self, client_id: str, client_secret: str, marketplace: str = "EBAY_US"):
        import httpx

        self.http = httpx.Client(timeout=30)
        r = self.http.post(
            "https://api.ebay.com/identity/v1/oauth2/token",
            auth=(client_id, client_secret),
            data={"grant_type": "client_credentials", "scope": "https://api.ebay.com/oauth/api_scope"},
        )
        r.raise_for_status()
        self.headers = {"Authorization": f"Bearer {r.json()['access_token']}", "X-EBAY-C-MARKETPLACE-ID": marketplace}

    def _get(self, path: str, params: dict) -> dict:
        for attempt in range(5):
            r = self.http.get(self.BASE + path, headers=self.headers, params=params)
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            return r.json()
        r.raise_for_status()
        return {}

    def search(self, params: dict) -> dict:
        return self._get("/item_summary/search", params)

    def items(self, item_ids: list[str]) -> list[dict]:
        return self._get("/item/", {"item_ids": ",".join(item_ids)}).get("items", [])

    def group(self, group_id: str) -> list[dict]:
        return self._get("/item/get_items_by_item_group", {"item_group_id": group_id}).get("items", [])
