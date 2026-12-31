"""Build ../self-hosted-ai.html from slice_counts.csv. Usage: python build_chart.py

If data/slices exists, slice_counts.csv is first written again from it. That
file holds only totals, so unlike data/ it can be public.
"""
import base64
import csv
import json
from pathlib import Path

from sort_owners import BULK, base

HERE = Path(__file__).parent
COUNTS = HERE / "slice_counts.csv"
TOOLS = [("openwebui", "Open WebUI", True), ("ollama", "Ollama", True),
         ("paperless", "Paperless", False), ("vaultwarden", "Vaultwarden", False)]
DATES = {"2025-05": "May 2025", "2025-11": "Nov 2025", "2026-05": "May 2026"}

if (HERE / "data/slices").exists():
    with open(COUNTS, "w", newline="") as f:
        out = csv.writer(f)
        out.writerow(["tool", "month", "domains"])
        for path in sorted((HERE / "data/slices").glob("*.json")):
            tool, start, _ = path.stem.split("_")
            rows = json.loads(path.read_text())
            out.writerow([tool, start[:7], len({base(r[0]) for r in rows if r[3] not in BULK})])

counts = {(r["tool"], r["month"]): int(r["domains"]) for r in csv.DictReader(open(COUNTS))}
data = {"dates": list(DATES.values()),
        "tools": [{"name": name, "ai": ai, "counts": [counts[key, m] for m in DATES]}
                  for key, name, ai in TOOLS]}
font = base64.b64encode((HERE / "../font/overpass-latin.woff2").read_bytes()).decode()
page = (HERE / "chart_template.html").read_text(encoding="utf-8")
page = page.replace("/*FONT*/", font).replace("/*DATA*/{}", json.dumps(data))
(HERE / "../self-hosted-ai.html").write_text(page, encoding="utf-8")
print(data)
