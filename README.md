# ebay-store-export

Export a whole eBay seller catalog (100K+ listings) to CSV and Excel through eBay's official Browse API:
item ID, title, URL, brand, MPN, price, quantity sold, condition, category and one row per variation.

## The two problems it solves

**The 10,000 result limit.** The Browse API returns at most 10,000 results per query, so a 100K store cannot
be paged through with one search. The crawler queries by category and price range; when eBay reports more
than 10,000 results for a slice, it splits the price range in half and tries again. The slices do not overlap,
and item IDs are deduplicated anyway. In the test, a 25,000 listing store is exported completely with 139 search calls.

**MPN in two places.** Sellers put the part number either in eBay's MPN field or in item specifics under several
names ("Manufacturer Part Number", "MFR Part Number", "Part Number"). The exporter checks both, records where it
found the value (`mpn_source`), ignores "Does Not Apply", and lists every empty field per row in `missing`,
so gaps are visible instead of silent.

```
summaries (search, 200 per page, sliced under 10K)  →  details (20 items per call)  →  variation groups  →  CSV + XLSX (listings + summary sheet)
```

Retries with backoff on 429 and 5xx. `--sample 100` stops after 100 listings for a test export.

## Run

```bash
pip install -e ".[dev]"
pytest                                      # fake API with eBay's real limits, no keys needed

export EBAY_CLIENT_ID=... EBAY_CLIENT_SECRET=...   # free eBay developer keys
python -m ebay_export SELLER_NAME 12576 --sample 100 --out sample
python -m ebay_export SELLER_NAME 12576 58058 --out full_store
```

## Status

A sample, tested against a fake API that enforces the 200 per page, 20 per detail call and 10,000 per query limits.
Not yet run against a live store. Sold quantity is what eBay exposes as `estimatedSoldQuantity`; some listings do
not show it, and those rows say so in `missing`.
