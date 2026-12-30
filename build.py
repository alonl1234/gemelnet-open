#!/usr/bin/env python3
"""Build the static data files under site/data from data.gov.il."""
import json
import pathlib
import sys

import gemelnet

OUT = pathlib.Path(__file__).parent / "site" / "data"
SOURCES = {
    "g": gemelnet.RESOURCES["current"],                # Gemel-Net
    "p": "6d47d6b5-cb08-488b-b333-f1e717b1e1bd",      # Pensia-Net
    "i": "c6c62cc7-fe02-4b18-8f3e-813abfbb4647",      # Bituah-Net
}
# Products whose transfers can be read as money moving between managers.
FLOW_PRODUCTS = ["קרנות השתלמות", "קופת גמל להשקעה", "תגמולים ואישית לפיצויים"]
FIELDS = {
    "assets": "TOTAL_ASSETS", "fee": "AVG_ANNUAL_MANAGEMENT_FEE",
    "deposit_fee": "AVG_DEPOSIT_FEE", "month": "MONTHLY_YIELD",
    "ytd": "YEAR_TO_DATE_YIELD", "y3": "YIELD_TRAILING_3_YRS",
    "y5": "YIELD_TRAILING_5_YRS", "std": "STANDARD_DEVIATION",
    "sharpe": "SHARPE_RATIO", "stocks": "STOCK_MARKET_EXPOSURE",
    "foreign": "FOREIGN_EXPOSURE", "currency": "FOREIGN_CURRENCY_EXPOSURE",
}
EXPOSURES = ("stocks", "foreign", "currency")


def period(row):
    return int(row["REPORT_PERIOD"])


def number(value):
    return None if value is None else round(float(value), 2)


def fund(source, row):
    item = {key: number(row.get(column)) for key, column in FIELDS.items()}
    for key in EXPOSURES:  # reported in NIS millions; publish as % of assets
        amount, assets = item[key], item["assets"]
        item[key] = round(100 * amount / assets, 1) if amount is not None and assets else None
    item.update(
        source=source, id=int(row["FUND_ID"]), name=row["FUND_NAME"].strip(),
        manager=(row.get("MANAGING_CORPORATION") or row.get("PARENT_COMPANY_NAME") or "").strip(),
        kind=row["FUND_CLASSIFICATION"], population=row.get("TARGET_POPULATION"),
        track=" / ".join(filter(None, [row.get("SPECIALIZATION"), row.get("SUB_SPECIALIZATION")])),
    )
    return item


def build_flows(rows):
    periods = sorted({period(r) for r in rows})
    index = {p: i for i, p in enumerate(periods)}
    products = {name: {} for name in FLOW_PRODUCTS}
    for r in rows:
        managers = products.get(r["FUND_CLASSIFICATION"])
        if managers is None:
            continue
        entry = managers.setdefault(r["MANAGING_CORPORATION"].strip(),
                                    {"flow": [0.0] * len(periods), "assets": 0.0})
        entry["flow"][index[period(r)]] += float(r["INTERNAL_TRANSFERS"] or 0)
        if period(r) == periods[-1]:
            entry["assets"] += float(r["TOTAL_ASSETS"] or 0)
    for managers in products.values():
        for entry in managers.values():
            entry["flow"] = [round(v, 1) for v in entry["flow"]]
            entry["assets"] = round(entry["assets"], 1)
    return {"periods": periods, "products": products}


def build_funds(data):
    funds, latest = [], {}
    for source, rows in data.items():
        latest[source] = max(period(r) for r in rows)
        funds += [fund(source, r) for r in rows if period(r) == latest[source]]
    funds.sort(key=lambda f: (f["source"], f["id"]))
    return {"periods": latest, "funds": funds}


def check(new, old):
    """Refuse to replace good data with a broken or truncated source file."""
    for source in SOURCES:
        count = sum(f["source"] == source for f in new["funds"])
        if not count:
            raise RuntimeError(f"No funds from source {source}")
        if old:
            before = sum(f["source"] == source for f in old["funds"])
            if count < before * 0.8:
                raise RuntimeError(f"Source {source} shrank: {before} -> {count}")
            if new["periods"][source] < old["periods"][source]:
                raise RuntimeError(f"Source {source} moved back in time")


def main():
    data = {source: gemelnet.fetch(resource) for source, resource in SOURCES.items()}
    funds, flows = build_funds(data), build_flows(data["g"])
    path = OUT / "funds.json"
    check(funds, json.loads(path.read_text("utf-8")) if path.exists() else None)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, content in (("funds", funds), ("flows", flows)):
        text = json.dumps(content, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        (OUT / f"{name}.json").write_text(text + "\n", "utf-8")
    print(f"{len(funds['funds'])} funds, periods {funds['periods']}")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError) as error:
        sys.exit(f"Error: {error}")
