"""Turn Browse API items into flat rows, one per listing, and one per variation."""
from __future__ import annotations

COLUMNS = ["item_id", "legacy_item_id", "title", "url", "brand", "mpn", "mpn_source", "price", "currency",
           "quantity_sold", "condition", "category", "variation", "item_group_id", "missing"]

MPN_ASPECTS = ("Manufacturer Part Number", "MPN", "MFR Part Number", "Part Number")


def aspect(item: dict, names: tuple[str, ...]) -> str:
    for a in item.get("localizedAspects", []):
        if a.get("name") in names and a.get("value") not in (None, "", "Does Not Apply", "Does not apply"):
            return a["value"]
    return ""


def to_row(item: dict) -> dict:
    mpn, src = item.get("mpn", ""), "mpn field"
    if not mpn or mpn.lower() == "does not apply":
        mpn, src = aspect(item, MPN_ASPECTS), "item specifics"
    if not mpn:
        src = ""
    brand = item.get("brand") or aspect(item, ("Brand", "Manufacturer"))
    sold = None
    for av in item.get("estimatedAvailabilities", []):
        if "estimatedSoldQuantity" in av:
            sold = av["estimatedSoldQuantity"]
    variation = "; ".join(f"{a['name']}={a['value']}" for a in item.get("localizedAspects", [])
                          if a.get("name") in ("Color", "Size", "Storage Capacity", "Model"))
    row = {
        "item_id": item["itemId"],
        "legacy_item_id": item.get("legacyItemId", ""),
        "title": item.get("title", ""),
        "url": item.get("itemWebUrl", ""),
        "brand": brand,
        "mpn": mpn,
        "mpn_source": src,
        "price": item.get("price", {}).get("value", ""),
        "currency": item.get("price", {}).get("currency", ""),
        "quantity_sold": sold if sold is not None else "",
        "condition": item.get("condition", ""),
        "category": item.get("categoryPath", ""),
        "variation": variation if item.get("primaryItemGroup") else "",
        "item_group_id": (item.get("primaryItemGroup") or {}).get("itemGroupId", ""),
    }
    row["missing"] = ",".join(k for k in ("brand", "mpn", "quantity_sold") if row[k] in ("", None))
    return row
