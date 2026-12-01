"""python -m ebay_export SELLER CATEGORY_ID [CATEGORY_ID ...] [--sample 100] [--out store]"""
from __future__ import annotations

import argparse
import json
import logging
import os

from .api import Browse
from .crawl import summaries
from .export import detailed_rows, write

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    p = argparse.ArgumentParser()
    p.add_argument("seller")
    p.add_argument("categories", nargs="+", help="top-level eBay category IDs the seller lists in")
    p.add_argument("--sample", type=int, help="stop after this many listings (test export)")
    p.add_argument("--out", default="store")
    a = p.parse_args()
    api = Browse(os.environ["EBAY_CLIENT_ID"], os.environ["EBAY_CLIENT_SECRET"])
    rows = list(detailed_rows(api, summaries(api, a.seller, a.categories, limit=a.sample)))
    print(json.dumps(write(rows, f"{a.out}.csv", f"{a.out}.xlsx"), indent=2))
