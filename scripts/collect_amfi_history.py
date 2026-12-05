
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

BASE_URL = (
    "https://portal.amfiindia.com/"
    "DownloadNAVHistoryReport_Po.aspx"
)

TODAY = date.today()
FROM_DATE = TODAY - timedelta(days=89)

def amfi_date(value):
    return value.strftime("%d-%b-%Y")

rows = 0
output = DATA / "amfi_history.csv.gz"

with gzip.open(output, "wt", encoding="utf-8", newline="") as gz:
    writer = csv.writer(gz)

    writer.writerow([
        "scheme_code",
        "scheme_name",
        "isin_growth",
        "isin_reinvestment",
        "nav",
        "nav_date",
        "fund_type"
    ])

    for fund_type in [1, 2, 3]:
        url = (
            f"{BASE_URL}?tp={fund_type}"
            f"&frmdt={amfi_date(FROM_DATE)}"
            f"&todt={amfi_date(TODAY)}"
        )

        request = urllib.request.Request(
            url,
            headers={
                "User-Agent": "SmartInvestorResearch/0.3"
            }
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

                for line in raw.splitlines():
                    parts = line.split(";")

                    if len(parts) < 8:
                        continue

                    code = parts[0].strip()

                    if not code.isdigit():
                        continue

                    try:
                        nav = float(parts[4].strip())
                    except ValueError:
                        continue

                    if nav <= 0:
                        continue

                    writer.writerow([
                        code,
                        parts[1].strip(),
                        parts[2].strip(),
                        parts[3].strip(),
                        nav,
                        parts[7].strip(),
                        fund_type
                    ])

                    rows += 1

                success = True
                break

            except Exception as error:
                print(
                    f"Type {fund_type}, attempt "
                    f"{attempt + 1}: {error}"
                )
                time.sleep(10 * (attempt + 1))

        if not success:
            raise SystemExit(
                f"AMFI history failed for type {fund_type}"
            )

status = (
    f"Success | Records: {rows} | "
    f"From: {FROM_DATE} | To: {TODAY}"
)

(DATA / "history_collection_status.txt").write_text(
    status + "\nCollected UTC: "
    + datetime.now(timezone.utc).isoformat(),
    encoding="utf-8"
)

if rows == 0:
    raise SystemExit("No historical NAV records received.")

print(status)
