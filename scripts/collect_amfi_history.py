
import csv
import gzip
import time
import urllib.request
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

OUTPUT = DATA / "amfi_history.csv.gz"
STATUS = DATA / "history_collection_status.txt"

TODAY = date.today()
FROM_DATE = TODAY - timedelta(days=89)

BASE_URL = (
    "https://portal.amfiindia.com/"
    "DownloadNAVHistoryReport_Po.aspx"
)

FIELDS = [
    "scheme_code", "scheme_name", "isin_growth",
    "isin_reinvestment", "nav", "nav_date", "fund_type"
]

def fmt_date(d):
    return d.strftime("%d-%b-%Y")

def parse_date(value):
    for fmt in ("%d-%b-%Y", "%d-%b-%y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    raise ValueError("Unknown NAV date: " + value)

records = {}

# Preserve previous history
if OUTPUT.exists():
    with gzip.open(OUTPUT, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            records[(row["scheme_code"], row["nav_date"])] = row

for fund_type in (1, 2, 3):
    chunk_start = FROM_DATE

    while chunk_start <= TODAY:
        chunk_end = min(chunk_start + timedelta(days=6), TODAY)

        url = (
            f"{BASE_URL}?tp={fund_type}"
            f"&frmdt={fmt_date(chunk_start)}"
            f"&todt={fmt_date(chunk_end)}"
        )

        request = urllib.request.Request(
            url,
            headers={"User-Agent": "SmartInvestorResearch/0.6"}
        )

        success = False

        for attempt in range(3):
            try:
                with urllib.request.urlopen(
                    request, timeout=180
                ) as response:
                    raw = response.read().decode(
                        "utf-8-sig", errors="replace"
                    )

                chunk_records = []

                for line in raw.splitlines():
                    parts = [p.strip() for p in line.split(";")]

                    if len(parts) < 8:
                        continue

                    code = parts[0]

                    if not code.isdigit():
                        continue

                    try:
                        nav = float(parts[6].replace(",", ""))
                        nav_date = parse_date(parts[7])
                    except (ValueError, IndexError):
                        continue

                    if nav <= 0:
                        continue

                    row = {
                        "scheme_code": code,
                        "scheme_name": " ".join(
                            p for p in parts[1:4] if p
                        ),
                        "isin_growth": parts[4],
                        "isin_reinvestment": parts[5],
                        "nav": str(nav),
                        "nav_date": nav_date,
                        "fund_type": str(fund_type)
                    }

                    chunk_records.append(row)

                if not chunk_records:
                    raise ValueError(
                        f"No valid rows. Response size: {len(raw)}. "
                        f"Preview: {raw[:300]!r}"
                    )

                for row in chunk_records:
                    key = (row["scheme_code"], row["nav_date"])
                    records[key] = row

                print(
                    f"Type {fund_type}: {chunk_start} to "
                    f"{chunk_end}: {len(chunk_records)} records"
                )

                success = True
                break

            except Exception as error:
                print(f"Attempt {attempt + 1}: {error}")
                time.sleep(10 * (attempt + 1))

        if not success:
            raise SystemExit(
                f"Failed for type {fund_type}, "
                f"{chunk_start} to {chunk_end}"
            )

        chunk_start = chunk_end + timedelta(days=1)

# Save merged history
sorted_records = sorted(
    records.values(),
    key=lambda r: (r["scheme_code"], r["nav_date"])
)

with gzip.open(OUTPUT, "wt", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=FIELDS)
    writer.writeheader()
    writer.writerows(sorted_records)

collected_at = datetime.now(timezone.utc).isoformat()

STATUS.write_text(
    f"Success\nTotal records: {len(sorted_records)}\n"
    f"From: {FROM_DATE}\nTo: {TODAY}\n"
    f"Collected UTC: {collected_at}\n",
    encoding="utf-8"
)

print(f"Historical NAV successful: {len(sorted_records)} records")
