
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

FIELDNAMES = [
    "scheme_code", "scheme_name",
    "isin_growth", "isin_reinvestment",
    "nav", "nav_date", "fund_type"
]

def fmt_date(value):
    return value.strftime("%d-%b-%Y")

# Load and preserve previous records
records = {}

if OUTPUT.exists():
    with gzip.open(OUTPUT, "rt", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            records[(row["scheme_code"], row["nav_date"])] = row

# Download in 7-day chunks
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
            headers={"User-Agent": "SmartInvestorResearch/0.5"}
        )

        success = False

        for attempt in range(3):
            try:
                with urllib.request.urlopen(
                    request, timeout=180
                ) as response:
                    raw = response.read().decode(
                        "utf-8", errors="replace"
                    )

                chunk_records = []

                for line in raw.splitlines():
                    parts = line.strip().split(";")

                    if len(parts) < 8:
                        continue

                    code = parts[0].strip()

                    if not code.isdigit():
                        continue

                    try:
                        nav = float(parts[4].strip())
                        nav_date = datetime.strptime(
                            parts[7].strip(), "%d-%b-%Y"
                        ).date().isoformat()
                    except (ValueError, IndexError):
                        continue

                    if nav <= 0:
                        continue

                    chunk_records.append({
                        "scheme_code": code,
                        "scheme_name": parts[1].strip(),
                        "isin_growth": parts[2].strip(),
                        "isin_reinvestment": parts[3].strip(),
                        "nav": str(nav),
                        "nav_date": nav_date,
                        "fund_type": str(fund_type)
                    })

                if not chunk_records:
                    raise ValueError(
                        f"No records in response. "
                        f"Response size: {len(raw)} bytes. "
                        f"Preview: {raw[:200]!r}"
                    )

                for row in chunk_records:
                    key = (row["scheme_code"], row["nav_date"])
                    records[key] = row

                print(
                    f"Type {fund_type}: "
                    f"{chunk_start} to {chunk_end} - "
                    f"{len(chunk_records)} records"
                )

                success = True
                break

            except Exception as error:
                print(
                    f"Attempt {attempt + 1}, type {fund_type}, "
                    f"{chunk_start}: {error}"
                )
                time.sleep(10 * (attempt + 1))

        if not success:
            raise SystemExit(
                f"Failed: type {fund_type}, "
                f"{chunk_start} to {chunk_end}"
            )

        chunk_start = chunk_end + timedelta(days=1)

# Save merged, deduplicated history
sorted_records = sorted(
    records.values(),
    key=lambda row: (row["scheme_code"], row["nav_date"])
)

with gzip.open(
    OUTPUT, "wt", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(f, fieldnames=FIELDNAMES)
    writer.writeheader()
    writer.writerows(sorted_records)

collected_at = datetime.now(timezone.utc).isoformat()

STATUS.write_text(
    f"Success\nTotal records: {len(sorted_records)}\n"
    f"From: {FROM_DATE}\nTo: {TODAY}\n"
    f"Collected UTC: {collected_at}\n",
    encoding="utf-8"
)

print(
    f"Historical NAV collection successful: "
    f"{len(sorted_records)} records"
)
