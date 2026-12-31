"""Clean the export of the German data centre register (RZReg).

Source: https://rechenzentrumsregister.bund.de/de/annual-reports/
Usage:  python clean.py [input.xlsx] [output.csv]     (needs openpyxl)

The input is never changed. No row is dropped and no reported value is
corrected: withheld values ("n.v.") become empty cells, and doubtful entries
are named in `flags`. Percent columns (ref_pct, erf_pct) run from 0 to 100.
Traffic and bandwidth keep the export's names because it states no units.

Added columns
  plz_zone             first digit of the postcode (not a federal state)
  capacity_withheld    True if the operator withheld its capacity
  avg_load_kw          total_kwh / hours in the reporting year
  connection_use_pct   avg_load_kw / connected_kw
  it_use_pct           (avg_load_kw / pue) / it_kw, an estimate
  flags                doubtful entries, separated by ";"
Both use columns are empty where the capacity looks like a placeholder.

Flags (thresholds are judgement calls: change them below)
  capacity_placeholder   a capacity of 10 kW or less
  use_over_connection    average load above the stated connection
  it_use_over_100        estimated IT load above the stated IT capacity
  it_over_connection     IT capacity above the total connection
  size_class_mismatch    IT capacity outside the stated size class
  very_low_use           average load under 2% of the connection
  pue_high               PUE above 3
  pue_near_1             PUE below 1.03
  reuse_over_100         ERF above 100%
  reuse_mismatch         ERF differs from reused heat / total_kwh by > 5 points
  reused_over_released   more heat reused than released
  heat_over_consumption  heat released more than 10% above power used
  wue_high               WUE above 10
"""
import csv
import sys
from pathlib import Path

from openpyxl import load_workbook

HOURS = 8760  # reporting year 2025; use 8784 for a leap year
PLACEHOLDER_KW = 10
PUE_HIGH, PUE_LOW, WUE_HIGH = 3, 1.03, 10
LOW_USE_PCT = 2

COLUMNS = {
    "Name": "name", "Owner": "owner", "Operator": "operator",
    "Size Class": "size_class", "Postal Code": "plz",
    "Surface Area (m²)": "area_m2", "Connected Load IT (kW)": "it_kw",
    "Connected Load Non-Redundant (kW)": "connected_kw",
    "Incoming Traffic": "incoming_traffic", "Outgoing Traffic": "outgoing_traffic",
    "Incoming Bandwidth": "incoming_bandwidth",
    "Outgoing Bandwidth": "outgoing_bandwidth",
    "Total Consumption (kWh)": "total_kwh", "REF": "ref_pct", "PUE": "pue",
    "ERF": "erf_pct", "Cooling Efficiency Ratio": "cer", "WUE": "wue",
    "Waste Heat Released (kWh)": "heat_released_kwh",
    "Waste Heat Reused (kWh)": "heat_reused_kwh",
    "Avg Waste Heat Temp in °C": "heat_temp_c",
}
TEXT = {"name", "owner", "operator", "size_class", "plz"}
MISSING = {"n.v.", "VnV", "", None}
SIZES = {  # export name: (label, lower kW, upper kW)
    "Less500kW": ("<500 kW", 0, 500), "Less1MW": ("500 kW-1 MW", 500, 1000),
    "Less5MW": ("1-5 MW", 1000, 5000), "Less10MW": ("5-10 MW", 5000, 10000),
    "Less50MW": ("10-50 MW", 10000, 50000),
    "Less100MW": ("50-100 MW", 50000, 100000),
}
ADDED = ["plz_zone", "capacity_withheld", "avg_load_kw", "connection_use_pct",
         "it_use_pct", "flags"]


def convert(column, value):
    if isinstance(value, str):
        value = " ".join(value.split())
    if value in MISSING:
        return None
    if column == "plz":
        return str(value).zfill(5)
    if column not in TEXT and not isinstance(value, (int, float)):
        raise ValueError(f"unexpected value in {column}: {value!r}")
    return value


def enrich(r):
    size, low, high = SIZES[r["size_class"].removeprefix("datacenterSizeClass")]
    r["size_class"] = size
    it, conn, kwh, pue = r["it_kw"], r["connected_kw"], r["total_kwh"], r["pue"]
    load = kwh / HOURS
    it_ok = it is not None and it > PLACEHOLDER_KW
    conn_ok = conn is not None and conn > PLACEHOLDER_KW
    conn_use = 100 * load / conn if conn_ok else None
    it_use = 100 * load / pue / it if it_ok and pue else None
    released, reused = r["heat_released_kwh"], r["heat_reused_kwh"]

    checks = {
        "capacity_placeholder": (it is not None and not it_ok)
                                or (conn is not None and not conn_ok),
        "use_over_connection": conn_ok and conn_use > 100,
        "it_use_over_100": it_use is not None and it_use > 100,
        "it_over_connection": it_ok and conn_ok and it > conn,
        "size_class_mismatch": it_ok and not low <= it <= high,
        "very_low_use": conn_ok and conn_use < LOW_USE_PCT,
        "pue_high": pue > PUE_HIGH,
        "pue_near_1": pue < PUE_LOW,
        "reuse_over_100": r["erf_pct"] > 100,
        "reuse_mismatch": abs(r["erf_pct"] - 100 * reused / kwh) > 5,
        "reused_over_released": reused > released,
        "heat_over_consumption": released > 1.1 * kwh,
        "wue_high": r["wue"] > WUE_HIGH,
    }
    r["plz_zone"] = r["plz"][0]
    r["capacity_withheld"] = it is None or conn is None
    r["avg_load_kw"] = round(load, 1)
    r["connection_use_pct"] = None if conn_use is None else round(conn_use, 1)
    r["it_use_pct"] = None if it_use is None else round(it_use, 1)
    r["flags"] = ";".join(k for k, bad in checks.items() if bad)
    return r


def main():
    here = Path(__file__).parent
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else here / "Rechenzentren-Verzeichnis.xlsx"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else here / "rechenzentren_clean.csv"
    header, *body = load_workbook(src).worksheets[0].iter_rows(values_only=True)
    if set(header) != set(COLUMNS):
        raise SystemExit(f"The export's columns changed: {set(header) ^ set(COLUMNS)}")
    names = [COLUMNS[h] for h in header]
    rows = [enrich({n: convert(n, v) for n, v in zip(names, row)}) for row in body]
    with open(dst, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, names + ADDED)
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows, {sum(bool(r['flags']) for r in rows)} flagged -> {dst}")


if __name__ == "__main__":
    main()
