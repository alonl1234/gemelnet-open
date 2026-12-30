#!/usr/bin/env python3
"""Fetch and compare Israeli provident-fund data (Gemel-Net) from data.gov.il.

Standard library only. Data source: Capital Market, Insurance and Savings
Authority, via data.gov.il. Informational only, not pension advice.
"""
import argparse
import csv
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

API = "https://data.gov.il/api/3/action/datastore_search"
RESOURCES = {
    "1999-2022": "91c849ed-ddc4-472b-bd09-0f5486cea35c",
    "2023": "2016d770-f094-4a2e-983e-797c26479720",
    "current": "a30dcbea-a1d2-482c-ae29-8f781f5025fb",  # 2024 onwards
}
PAGE = 10000
SORT_FIELDS = [
    "MONTHLY_YIELD", "YEAR_TO_DATE_YIELD", "YIELD_TRAILING_3_YRS",
    "YIELD_TRAILING_5_YRS", "AVG_ANNUAL_MANAGEMENT_FEE", "SHARPE_RATIO",
    "STANDARD_DEVIATION", "TOTAL_ASSETS",
]


def get_page(resource_id, offset, limit=PAGE, retries=3):
    query = urllib.parse.urlencode({
        "resource_id": resource_id, "limit": limit, "offset": offset, "sort": "_id",
    })
    request = urllib.request.Request(
        f"{API}?{query}", headers={"User-Agent": "gemelnet-open/0.1"})
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                body = json.load(response)
            if not body.get("success"):
                raise RuntimeError(f"API error: {body.get('error')}")
            return body["result"]
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            if attempt == retries - 1:
                raise
            time.sleep(2 ** attempt)


def fetch(resource_id, page=get_page):
    """Return every row, failing loudly if the download is incomplete."""
    rows, total = [], None
    while total is None or len(rows) < total:
        result = page(resource_id, len(rows))
        total = result["total"]
        if not result["records"]:
            break
        rows.extend(result["records"])
    if len(rows) != total:
        raise RuntimeError(f"Incomplete download: {len(rows)} of {total} rows")
    for row in rows:
        row.pop("_id", None)
    return rows


def compare(rows, sort, classification=None, specialization=None, ascending=False):
    """Rows of the latest period, filtered; rows without a value are dropped."""
    latest = max(int(r["REPORT_PERIOD"]) for r in rows)
    picked = [
        r for r in rows
        if int(r["REPORT_PERIOD"]) == latest
        and r.get(sort) is not None
        and (not classification or classification in (r["FUND_CLASSIFICATION"] or ""))
        and (not specialization or specialization in (r["SPECIALIZATION"] or ""))
    ]
    picked.sort(key=lambda r: float(r[sort]), reverse=not ascending)
    return latest, picked


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("fetch", help="download a dataset to CSV")
    p.add_argument("--dataset", choices=RESOURCES, default="current")
    p.add_argument("-o", "--output", default="gemelnet.csv")

    p = sub.add_parser("compare", help="table of funds for the latest month")
    p.add_argument("--sort", choices=SORT_FIELDS, default="YIELD_TRAILING_3_YRS")
    p.add_argument("--ascending", action="store_true")
    p.add_argument("--classification", help='e.g. "קרנות השתלמות"')
    p.add_argument("--specialization", help='e.g. "מניות"')
    p.add_argument("-n", "--limit", type=int, default=20)

    args = parser.parse_args()
    if args.command == "fetch":
        rows = fetch(RESOURCES[args.dataset])
        with open(args.output, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(f"{len(rows)} rows -> {args.output}")
    else:
        latest, rows = compare(fetch(RESOURCES["current"]), args.sort,
                               args.classification, args.specialization, args.ascending)
        print(f"Period {latest} | {len(rows)} funds | sorted by {args.sort}")
        for r in rows[:args.limit]:
            print(f"{r[args.sort]:>10}  {r['FUND_ID']:>6}  {r['FUND_NAME']}")
        print("Source: Capital Market Authority, data.gov.il. Not pension advice.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, urllib.error.URLError, TimeoutError) as error:
        sys.exit(f"Error: {error}")
