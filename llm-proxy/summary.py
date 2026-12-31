"""Print first appearances per half-year by owner type, and the tool comparison."""
import csv
import json
from collections import Counter

from sort_owners import BULK, DATA, base

rows = list(csv.DictReader(open(DATA / "owners.csv", encoding="utf-8")))


def half(row):
    date = min(filter(None, (row["openwebui_first"], row["ollama_first"])))
    return date[:4] + ("H1" if date[5:7] < "07" else "H2")


print("First appearances. Only the sampled rows are a random sample; named groups are complete.")
print("all domains", sorted(Counter(map(half, rows)).items()))
sampled = [r for r in rows if r["sampled"] == "1"]
print("sampled", len(sampled), sorted(Counter(map(half, sampled)).items()))
for kind, n in Counter(r["type"] for r in rows).most_common():
    print(f"{kind} ({n})", sorted(Counter(half(r) for r in rows if r["type"] == kind).items()))

print("\nDomains with a certificate expiring on days 20-29 of the month")
for path in sorted((DATA / "slices").glob("*.json")):
    tool, start, _ = path.stem.split("_")
    print(tool, start[:7], len({base(r[0]) for r in json.loads(path.read_text()) if r[3] not in BULK}))
