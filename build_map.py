"""Build map.html from rechenzentren_clean.csv.

Usage: python build_map.py        (standard library only)

Needs, beside this script: rechenzentren_clean.csv, map_template.html,
operators.csv           operator groups, sorted by hand: edit it to move one
geo/plz_geocoord.csv    postcode centres, WZB (Apache 2.0)
geo/states.json         state outlines, Natural Earth (public domain)
font/overpass-latin.woff2   embedded, so the map loads nothing from other servers
"""
import base64
import csv
import json
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).parent


def read(name):
    with open(HERE / name, encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


def number(text):
    return float(text) if text else None


GROUPS = {"pro": 0, "own": 1, "public": 2}


def main():
    operators = {r[0]: (GROUPS[r[1]], int(r[2] == "yes")) for r in read("operators.csv")[1:]}
    centres = {r[0].zfill(5): (float(r[1]), float(r[2])) for r in read("geo/plz_geocoord.csv")[1:]}
    header, *body = read("rechenzentren_clean.csv")
    missing = {row[header.index("operator")] for row in body} - set(operators)
    if missing:
        raise SystemExit(f"Add these to operators.csv: {sorted(missing)}")
    groups = defaultdict(list)
    for row in body:
        r = dict(zip(header, row))
        connected, it = number(r["connected_kw"]), number(r["it_kw"])
        known = connected is not None and connected > 10  # 1 kW is a placeholder
        groups[r["plz"]].append([
            r["operator"], r["name"], connected if known else None,
            it if known else None, number(r["avg_load_kw"]), number(r["pue"]), r["flags"],
            *operators[r["operator"]]])
    points = []
    for plz, sites in sorted(groups.items()):
        # Company postcodes have no area: use the nearest number in the same region.
        near = plz if plz in centres else min(
            (c for c in centres if c[:2] == plz[:2]), key=lambda c: abs(int(c) - int(plz)))
        lat, lng = centres[near]
        points.append({"plz": plz, "lat": round(lat, 4), "lng": round(lng, 4),
                       "approx": near != plz, "sites": sites})
    html = (HERE / "map_template.html").read_text(encoding="utf-8")
    # "<" is escaped so that no name in the data can close the script tag.
    dump = lambda x: json.dumps(x, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    html = html.replace("/*POINTS*/[]", dump(points))
    html = html.replace("/*STATES*/[]", dump(json.loads((HERE / "geo/states.json").read_text())))
    font = (HERE / "font/overpass-latin.woff2").read_bytes()
    html = html.replace("/*FONT*/", base64.b64encode(font).decode("ascii"))
    (HERE / "map.html").write_text(html, encoding="utf-8")
    print(f"{len(points)} postcodes, {len(body)} sites, "
          f"{sum(p['approx'] for p in points)} postcodes placed at a neighbour")


if __name__ == "__main__":
    main()
