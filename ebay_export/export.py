"""Fetch details in batches of 20, expand variation groups, write CSV and Excel."""
from __future__ import annotations

import csv
from collections import Counter
from typing import Iterable, Iterator

from .api import Api
from .rows import COLUMNS, to_row


def batched(it: Iterable, n: int) -> Iterator[list]:
    buf = []
    for x in it:
        buf.append(x)
        if len(buf) == n:
            yield buf
            buf = []
    if buf:
        yield buf


def detailed_rows(api: Api, summaries: Iterable[dict]) -> Iterator[dict]:
    done_groups: set[str] = set()
    for batch in batched(summaries, 20):
        plain = [s["itemId"] for s in batch if "itemGroupHref" not in s]
        for item in api.items(plain) if plain else []:
            yield to_row(item)
        for s in batch:
            gid = s.get("itemGroupHref", "").rsplit("=", 1)[-1] if "itemGroupHref" in s else None
            if gid and gid not in done_groups:
                done_groups.add(gid)
                for item in api.group(gid):
                    yield to_row(item)


def write(rows: list[dict], csv_path: str, xlsx_path: str | None = None) -> dict:
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    missing = Counter(m for r in rows for m in r["missing"].split(",") if m)
    summary = {"rows": len(rows), "with_mpn": sum(1 for r in rows if r["mpn"]),
               "variations": sum(1 for r in rows if r["item_group_id"]),
               **{f"missing_{k}": v for k, v in missing.items()}}
    if xlsx_path:
        from openpyxl import Workbook

        wb = Workbook()
        ws = wb.active
        ws.title = "listings"
        ws.append(COLUMNS)
        for r in rows:
            ws.append([r[c] for c in COLUMNS])
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        s = wb.create_sheet("summary")
        for k, v in summary.items():
            s.append([k, v])
        wb.save(xlsx_path)
    return summary
