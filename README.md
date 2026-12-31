# German data centre capacity

An interactive map of Germany's published data centres: how much grid connection each postcode reserves, how much power it uses on average, and who runs the sites.

Open `map.html` in a browser. It is one file and needs no server.

## Main findings (reporting year 2025)

- 305 sites reserve 986 MW and draw 272 MW on average, or 28%.
- Commercial operators hold 58% of the reserved power, companies' own sites 26%, and the public sector and research 15%.
- The three groups use similar shares of what they reserve: 26%, 28% and 32%.

## Limits

- **Not the whole market.** The register publishes 325 sites one by one, while its own statistics count 488. Several large cloud firms are missing.
- **Average, not peak.** Average use is yearly electricity divided by 8,760 hours. Unused capacity is partly a safety reserve, and new sites fill up over years.
- **Two postcodes weigh heavily.** Without 65933 and 65474, which are nearly idle, the 28% becomes 31%.
- **Unchecked reports.** 43 sites have doubtful entries. They are flagged, not removed or corrected.
- **Operator groups are a judgement.** The register gives no type per site. 33 of the 170 operators are marked as borderline, with a reason.
- **One year only.** The data shows a snapshot, not growth over time.

## Files

| File | What it is |
|---|---|
| `Rechenzentren-Verzeichnis.xlsx` | Original export from the register, unchanged |
| `clean.py` | Turns the export into the CSV; its header explains every flag |
| `rechenzentren_clean.csv` | Cleaned data, one row per site |
| `operators.csv` | Group for each operator, sorted by hand |
| `build_map.py`, `map_template.html` | Build the map |
| `map.html` | The finished map; do not edit, it is overwritten |
| `geo/` | Postcode centres and state outlines |
| `font/` | Overpass font, embedded in the map |

## Rebuild

Needs Python 3.9 or later.

```sh
pip install openpyxl
python clean.py
python build_map.py
```

To move an operator to another group, edit `operators.csv` (`pro`, `own` or `public`) and run `build_map.py`.

For a new reporting year:

1. Save the old export under a dated name. The site offers only the latest year.
2. Replace the `.xlsx` and run both scripts. `build_map.py` stops and lists any operator missing from `operators.csv`.
3. Update what is typed in by hand: `HOURS` in `clean.py` (8,784 in a leap year), and the year, dates and site counts in `map_template.html` and this file.

## Sources

- Data: [Energieeffizienzregister für Rechenzentren (RZReg)](https://rechenzentrumsregister.bund.de/de/annual-reports/), downloaded 30 December 2026
- Postcode centres: [plz_geocoord](https://github.com/WZBSocialScienceCenter/plz_geocoord), WZB, Apache 2.0 (`geo/LICENSE-plz_geocoord.txt`)
- State outlines: [Natural Earth](https://www.naturalearthdata.com/), public domain, simplified
- Font: [Overpass](https://github.com/RedHatOfficial/Overpass), SIL Open Font License 1.1 (`font/LICENSE-overpass.txt`)
