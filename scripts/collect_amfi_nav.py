
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

URL = "https://portal.amfiindia.com/spages/NAVAll.txt"

request = urllib.request.Request(
    URL,
    headers={"User-Agent": "SmartInvestorResearch/0.2"}
)

with urllib.request.urlopen(request, timeout=60) as response:
    raw = response.read().decode("utf-8", errors="replace")

records = []

for line in raw.splitlines():
    parts = line.split(";")

    if len(parts) < 6:
        continue

    scheme_code = parts[0].strip()

    if not scheme_code.isdigit():
        continue

    try:
        if len(parts) >= 8:
            nav = float(parts[6].strip())
            nav_date = parts[7].strip()
        else:
            nav = float(parts[4].strip())
            nav_date = parts[5].strip()
    except (ValueError, IndexError):
        continue

    if nav <= 0 or not nav_date:
        continue

    records.append({
        "scheme_code": scheme_code,
        "isin_growth": parts[1].strip(),
        "isin_reinvestment": parts[2].strip(),
        "scheme_name": parts[3].strip(),
        "nav": nav,
        "nav_date": nav_date
    })

if not records:
    raise SystemExit(
        "No valid AMFI NAV records received. "
        "Check source response and file format."
    )

collected_at = datetime.now(timezone.utc).isoformat()

output = {
    "source": "AMFI",
    "source_url": URL,
    "collected_at_utc": collected_at,
    "record_count": len(records),
    "records": records
}

(DATA / "amfi_nav.json").write_text(
    json.dumps(output, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

status = {
    "source": "AMFI",
    "status": "success",
    "collected_at_utc": collected_at,
    "record_count": len(records)
}

(DATA / "collection_status.json").write_text(
    json.dumps(status, indent=2),
    encoding="utf-8"
)

print(f"AMFI collection successful: {len(records)} schemes")
