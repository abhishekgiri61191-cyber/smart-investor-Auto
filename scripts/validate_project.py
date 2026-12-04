
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]

manifest = json.loads((root / "manifest.json").read_text())
universe = json.loads((root / "data" / "universe.json").read_text())

required = [
    "index.html",
    "styles.css",
    "app.js",
    "manifest.json",
    "sw.js",
    "README.md"
]

missing = [name for name in required if not (root / name).exists()]

if missing:
    raise SystemExit("Missing files: " + ", ".join(missing))

if not manifest.get("icons"):
    raise SystemExit("PWA icons missing")

for icon in ["icons/icon-192.png", "icons/icon-512.png"]:
    if not (root / icon).exists():
        raise SystemExit("Missing " + icon)

print("Project structure valid. Market data scanner is not connected yet.")
