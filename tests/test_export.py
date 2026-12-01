"""A fake Browse API with a 25,000-listing store and eBay's real limits (200 per page, 10,000 per query)."""
import csv
import random
import re

from openpyxl import load_workbook

from ebay_export.crawl import summaries
from ebay_export.export import detailed_rows, write
from ebay_export.rows import to_row


class FakeBrowse:
    def __init__(self, n=25_000, seed=1):
        rnd = random.Random(seed)
        self.store = {}
        for i in range(n):
            iid = f"v1|{100000 + i}|0"
            price = round(rnd.lognormvariate(4, 1.2), 2)
            item = {"itemId": iid, "legacyItemId": str(100000 + i), "title": f"Part {i}",
                    "itemWebUrl": f"https://www.ebay.com/itm/{100000 + i}",
                    "price": {"value": f"{price:.2f}", "currency": "USD"}, "condition": "New",
                    "categoryPath": "Business & Industrial|Electrical Equipment", "localizedAspects": []}
            if i % 3 == 0:
                item["mpn"] = f"MPN-{i}"                       # MPN in the dedicated field
            elif i % 3 == 1:
                item["localizedAspects"].append({"name": "Manufacturer Part Number", "value": f"AS-{i}"})
            if i % 2 == 0:
                item["brand"] = "Siemens"
                item["estimatedAvailabilities"] = [{"estimatedSoldQuantity": i % 7}]
            self.store[iid] = item
        self.calls = 0

    def search(self, params):
        self.calls += 1
        m = re.search(r"price:\[([\d.]+)\.\.([\d.]*)\]", params["filter"])
        lo, hi = float(m.group(1)), float(m.group(2)) if m.group(2) else float("inf")
        hits = [it for it in self.store.values() if lo <= float(it["price"]["value"]) <= hi]
        off, lim = params["offset"], params["limit"]
        assert off + lim <= 10_000, "eBay rejects offsets past 10,000"
        return {"total": len(hits), "itemSummaries": [{"itemId": h["itemId"]} for h in hits[off:off + lim]]}

    def items(self, ids):
        assert len(ids) <= 20
        return [self.store[i] for i in ids]

    def group(self, gid):
        return []


def test_full_store_is_exported_despite_the_10k_query_limit():
    api = FakeBrowse()
    got = {s["itemId"] for s in summaries(api, "seller", ["12576"])}
    assert len(got) == 25_000


def test_sample_mode_stops_at_the_requested_count():
    api = FakeBrowse()
    assert len(list(summaries(api, "seller", ["12576"], limit=100))) == 100


def test_mpn_comes_from_the_field_or_the_item_specifics_and_gaps_are_reported(tmp_path):
    api = FakeBrowse(n=300)
    rows = list(detailed_rows(api, summaries(api, "seller", ["12576"])))
    by_id = {r["legacy_item_id"]: r for r in rows}
    assert by_id["100000"]["mpn"] == "MPN-0" and by_id["100000"]["mpn_source"] == "mpn field"
    assert by_id["100001"]["mpn"] == "AS-1" and by_id["100001"]["mpn_source"] == "item specifics"
    assert by_id["100002"]["mpn"] == "" and "mpn" in by_id["100002"]["missing"]
    summary = write(rows, str(tmp_path / "s.csv"), str(tmp_path / "s.xlsx"))
    assert summary["rows"] == 300 and summary["with_mpn"] == 200
    assert len(list(csv.DictReader(open(tmp_path / "s.csv")))) == 300
    assert load_workbook(tmp_path / "s.xlsx")["summary"]["A1"].value == "rows"


def test_variations_get_one_row_each():
    item = {"itemId": "v1|1|11", "title": "Shirt", "price": {"value": "9.99", "currency": "USD"},
            "primaryItemGroup": {"itemGroupId": "1"},
            "localizedAspects": [{"name": "Color", "value": "Red"}, {"name": "Size", "value": "M"}]}
    r = to_row(item)
    assert r["variation"] == "Color=Red; Size=M" and r["item_group_id"] == "1"
