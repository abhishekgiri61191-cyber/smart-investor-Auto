
import csv
import gzip
import json
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

INPUT = DATA / "amfi_history.csv.gz"
OUTPUT = DATA / "mf_performance.json"

if not INPUT.exists():
    raise SystemExit("Historical NAV file not found.")

funds = defaultdict(list)

with gzip.open(INPUT, "rt", encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        try:
            nav_date = date.fromisoformat(row["nav_date"])
            nav = float(row["nav"])
            if nav <= 0:
                continue
        except (ValueError, KeyError, TypeError):
            continue

        funds[row["scheme_code"]].append({
            "scheme_name": row["scheme_name"],
            "nav": nav,
            "date": nav_date.isoformat(),
            "fund_type": row.get("fund_type", "")
        })


def calculate_return(history, months):
    latest_date = date.fromisoformat(history[-1]["date"])
    target_date = latest_date - timedelta(days=30 * months)

    eligible = [
        item for item in history
        if date.fromisoformat(item["date"]) <= target_date
    ]

    if not eligible:
        return None, None

    base = eligible[-1]
    base_date = date.fromisoformat(base["date"])

    if (target_date - base_date).days > 10:
        return None, None

    latest_nav = history[-1]["nav"]
    base_nav = base["nav"]

    result = ((latest_nav / base_nav) - 1) * 100

    return round(result, 2), base["date"]


results = []

for scheme_code, history in funds.items():
    history.sort(key=lambda item: item["date"])

    latest = history[-1]

    return_1m, base_1m = calculate_return(history, 1)
    return_3m, base_3m = calculate_return(history, 3)

    results.append({
        "scheme_code": scheme_code,
        "scheme_name": latest["scheme_name"],
        "fund_type": latest["fund_type"],
        "latest_nav": latest["nav"],
        "nav_date": latest["date"],
        "return_1m_pct": return_1m,
        "return_1m_base_date": base_1m,
        "return_3m_pct": return_3m,
        "return_3m_base_date": base_3m
    })

results.sort(key=lambda item: item["scheme_name"].lower())

output = {
    "source": "AMFI",
    "calculated_at_utc": datetime.now(timezone.utc).isoformat(),
    "scheme_count": len(results),
    "method": "NAV-to-NAV return using latest available NAV and prior NAV on or before target date",
    "records": results
}

OUTPUT.write_text(
    json.dumps(output, ensure_ascii=False),
    encoding="utf-8"
)

print(f"Performance calculation successful: {len(results)} schemes")
print(f"Output saved: {OUTPUT}")
