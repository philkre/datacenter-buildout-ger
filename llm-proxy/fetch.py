"""Fetch .de hostnames of self-hosted tools from the public crt.sh database.

Usage: python fetch.py history|slices TOOL [TOOL ...]      (needs pg8000)

A name such as openwebui.example.de counts for the tool "openwebui".
history  all certificates, split by expiry date, to find when a name first appeared
slices   certificates expiring in the same ten days twice a year, to compare tools
Each file holds rows of [name, first issue date, log rows, issuer id].
Finished files are skipped: run again until nothing fails. crt.sh is a free,
shared service that often refuses connections, so keep WORKERS low.
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pg8000.native

DATA = Path(__file__).parent / "data"
WORKERS, CAP = 2, 20000  # a result with CAP rows is incomplete
EDGES = ["2023-01-01", "2024-01-01", "2024-07-01", "2025-01-01", "2025-07-01",
         "2026-01-01", "2026-07-01", "2026-10-01", "2027-01-01", "2029-01-01"]
WINDOWS = {
    "history": list(zip(EDGES, EDGES[1:])),
    "slices": [(f"{m}-20", f"{m}-30") for m in ("2023-11", "2024-05", "2024-11",
               "2025-05", "2025-11", "2026-05", "2026-11")],
}
SQL = """SELECT NAME_VALUE, min(nb)::text, count(*), ISSUER_CA_ID FROM (
  SELECT cai.NAME_VALUE, cai.ISSUER_CA_ID, x509_notBefore(cai.CERTIFICATE) nb
  FROM certificate_and_identities cai
  WHERE to_tsquery('certwatch', '''{tool}'':*') @@ identities(cai.CERTIFICATE)
    AND cai.NAME_VALUE ILIKE '{tool}.%.de'
    AND coalesce(x509_notAfter(cai.CERTIFICATE), 'infinity'::timestamp) >= '{start}'
    AND coalesce(x509_notAfter(cai.CERTIFICATE), 'infinity'::timestamp) < '{end}'
  LIMIT {cap}) x GROUP BY 1, 4"""


def fetch(mode, tool, start, end):
    path = DATA / mode / f"{tool}_{start}_{end}.json"
    if path.exists():
        return
    try:
        db = pg8000.native.Connection("guest", host="crt.sh", database="certwatch", timeout=50)
        rows = db.run(SQL.format(tool=tool, start=start, end=end, cap=CAP))
        db.close()
    except Exception as error:
        print(tool, start, "FAILED", str(error)[:120], flush=True)
        return
    path.write_text(json.dumps(rows))
    capped = " INCOMPLETE: row cap reached" if sum(r[2] for r in rows) >= CAP else ""
    print(tool, start, len(rows), "names" + capped, flush=True)


if __name__ == "__main__":
    mode, *tools = sys.argv[1:]
    if not all(t.replace("-", "").isalnum() for t in tools):
        raise SystemExit("Tool names may hold only letters, digits and hyphens.")
    (DATA / mode).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(WORKERS) as pool:
        for tool in tools:
            for start, end in WINDOWS[mode]:
                pool.submit(fetch, mode, tool, start, end)
