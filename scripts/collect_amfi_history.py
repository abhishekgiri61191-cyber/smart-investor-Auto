
import csv
import gzip
import io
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

def fmt_date(value):
    return value.strftime("%d-%b-%Y")

# Preserve existing historical records
records = {}

if OUTPUT.exists():
    with gzip.open(OUTPUT, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = (row["scheme_code"], row["nav_date"])
            records[key] = row

# Collect the latest 90 days for all three fund types
for fund_type in (1, 2, 3):
    url = (
        f"{BASE_URL}?tp={fund_type}"
        f"&frmdt={fmt_date(FROM_DATE)}"
        f"&todt={fmt_date(TODAY)}"
    )

    request = urllib.request.Request(
        url,
        headers={"User-Agent": "SmartInvestorResearch/0.4"}
    )

    new_count = 0
    success = False

    for attempt in range(3):
        try:
            with urllib.request.urlopen(
                request, timeout=180
            ) as response:
                raw = response.read().decode(
                    "utf-8", errors="replace"
                )

            for line in raw.splitlines():
                parts = line.strip().split(";")

                # Historical format has 8 columns:
                # Code, Name, ISIN1, ISIN2, NAV,
                # Repurchase, Sale, Date
                if len(parts) < 8:
                    continue

                scheme_code = parts[0].strip()

                if not scheme_code.isdigit():
                    continue

                try:
                    nav = float(parts[4].strip())
                    nav_date = datetime.strptime(
                        parts[7].strip(), "%d-%b-%Y"
                    ).date().isoformat()
                except ValueError:
                    continue

                if nav <= 0:
                    continue

                row = {
                    "scheme_code": scheme_code,
                    "scheme_name": parts[1].strip(),
                    "isin_growth": parts[2].strip(),
                    "isin_reinvestment": parts[3].strip(),
                    "nav": str(nav),
                    "nav_date": nav_date,
                    "fund_type": str(fund_type)
                }

                key = (scheme_code, nav_date)
                records[key] = row
                new_count += 1

            if new_count == 0:
                raise ValueError("No valid historical NAV rows received")

            success = True
            print(
                f"Fund type {fund_type}: "
                f"{new_count} rows received"
            )
            break

        except Exception as error:
            print(
                f"Attempt {attempt + 1}, "
                f"fund type {fund_type}: {error}"
            )
            time.sleep(10 * (attempt + 1))

    if not success:
        raise SystemExit(
            f"Historical NAV collection failed for type {fund_type}"
        )

# Save merged and deduplicated history
fieldnames = [
    "scheme_code",
    "scheme_name",
    "isin_growth",
    "isin_reinvestment",
    "nav",
    "nav_date",
    "fund_type"
]

sorted_records = sorted(
    records.values(),
    key=lambda x: (x["scheme_code"], x["nav_date"])
)

with gzip.open(
    OUTPUT, "wt", encoding="utf-8", newline=""
) as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(sorted_records)

collected_at = datetime.now(timezone.utc).isoformat()

STATUS.write_text(
    f"Success\n"
    f"Total records: {len(sorted_records)}\n"
    f"From: {FROM_DATE}\n"
    f"To: {TODAY}\n"
    f"Collected UTC: {collected_at}\n",
    encoding="utf-8"
)

print(f"Historical NAV collection successful: {len(sorted_records)} records")
