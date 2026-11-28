# T10 — Chargers

**Status:** in progress (all 133 candidates checked: 89 DC chargers, 17 coming soon; power values optional; attached to T09's graph)
**Last updated:** 2026-11-12

> **T17 update (2026-11-24):** 45 new candidates along the 11 new routes, classified with the source rules (`checked_with = "source rule (T17)"`): now 178 candidates and 98 DC chargers (18 coming soon); `chargers.py checkpoints` lists the 30 km circles still to check on PlugShare. See [T17](T17-more-trips.md).

## What it is

The DC fast chargers along the corridor today.

**Done when:** every checked charger is on the graph.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | Pull charging-station tags from OpenStreetMap near the corridor | Done: 44 OSM entries within 25 km of the route |
| 2 | Add EVIQ's opened sites and Tesla Superchargers (supercharge.info) | Done: 26 EVIQ sites, 11 Tesla sites (4 merged with their OSM node) |
| 3 | Check each by hand on PlugShare or Google Maps: does it exist, is it DC, what power? | Done for all 133 rows (PlugShare screenshots, plus supercharge.info for Tesla planned sites); power still blank except Tesla (250 kW) |
| 4 | Save a CSV (name, lat, lon, power kW, source, date checked) | Script done (`chargers.py final`), plus a `status` column; fills up as step 3 is done |
| 5 | Attach each charger to its nearest graph node | Done by T09's `data/roads/build_graph.py build`: 72 of 89 attached, in `data/processed/chargers_on_graph.csv` (see [T09](T09-road-graph.md)) |

## Files

All in [`data/chargers/`](../data/chargers/):

| File | What it is |
| --- | --- |
| `chargers.py` | The script. `fetch` builds `candidates.csv`; `final` builds `chargers.csv`. Python 3 only, no packages. |
| `candidates.csv` | Every candidate within 25 km of the route, sorted by km along the route, with blank columns for the hand check |
| `chargers.csv` | The result: checked DC chargers that are open or coming soon, with a `status` column (`open` / `coming soon`). Empty until step 3 is done. |
| `chargers_on_graph.csv` | Step 5 output, written by T09 to `data/processed/`: `chargers.csv` plus `node_id` and `node_km`, the graph node and its distance |
| `checkpoints.csv` | 30 circles (30 km radius, every 33 km along the route) that together cover the 25 km band; used to track which parts of the corridor have been searched on PlugShare |
| `raw/` | The downloads from 2026-11-12: route, OSM, supercharge.info (Saudi sites only), EVIQ. `fetch` reuses them; `fetch --refresh` downloads again. |

"Near the corridor" means within 25 km of the driving route from Riyadh centre to Jeddah centre (OSRM,
948 km, via Al Quwayiyah, Halaban, Zalim, north of Taif, and Makkah). 25 km is enough to include
the chargers in Taif, which the route passes about 20 km to the north. This route only filters
the candidates; T09 builds the real graph.

## How to do the hand check (step 3)

Open `candidates.csv` in Excel or Google Sheets. For each row, open `maps_url` (Google Maps) and/or
`source_url` (PlugShare for Tesla, the OSM page for OSM rows), and fill in:

| Column | Fill in |
| --- | --- |
| `exists` | `yes` (open today), `soon` (coming soon, e.g. PlugShare "coming soon" or Tesla `plan`), or `no` |
| `dc` | `yes` / `no` (DC fast charging: CCS2, CHAdeMO or Tesla; not AC Type 2 only) |
| `power_kw` | The highest DC power at the site, in kW |
| `date_checked` | The date you checked, `YYYY-MM-DD` |
| `checked_with` | `plugshare` or `google maps` |
| `notes` | Anything odd, e.g. "same site as sc9757", "AC only", "closed" |

Then run `python data/chargers/chargers.py final`. Running `fetch` again keeps what you filled in.

Suggested order: the 16 rows outside Riyadh and Jeddah first (km 171–879). They decide whether
the trip is possible; the 65 city rows matter only at the two ends.

**Add the chargers that only PlugShare shows**, open or coming soon, especially between km 171
and km 764. For each one, add a row with an `id` starting with `manual` (e.g. `manual01`),
its name, lat, lon, `km_along_route` (rough is fine), `source` = `plugshare`, and the check columns.
`fetch` keeps these rows.

**Method used for PlugShare-only chargers (2026-11-12).** Turki sends a screenshot of the PlugShare
map. Claude fixes the map's scale and position from pins of chargers already in the file whose
coordinates are known (their pins line up to within 0.2 km), then reads the position of every
orange (DC) pin that matches nothing in the file. Positions are good to about ±0.3 km; Turki
checked `manual01` and `manual02` against PlugShare and found them accurate. Names, plugs, power
and status come from each station's PlugShare page or details panel. Green pins (AC) are skipped.

**PlugShare legend (confirmed by Turki, 2026-11-12):** orange pin = CCS2 (DC), green pin = Type 2
(AC only), wrench icon = coming soon. From the screenshots: orange → `exists = yes`, `dc = yes`;
orange with wrench → `exists = soon`, `dc = yes`; green → `dc = no`. A source row with no orange
pin inside an area a screenshot covers gets `dc = no`. `checked_with = plugshare map screenshot`.

**Scope widened (2026-11-12).** Turki also added PlugShare DC sites off the Riyadh-Jeddah
corridor (Riyadh-Qassim road, Qassim, Madinah, Al-Kharj, north Jeddah), because the planner
may take other routes. Those rows have `(off corridor)` or a large `km_from_route` in
`candidates.csv`. Two things follow: T09's graph must include those roads for the chargers to
be usable, and the automatic sources (OSM, EVIQ, supercharge.info) are still filtered to 25 km
of the Riyadh-Jeddah route, so they do not yet cover the wider area. **Decision:** widen that
filter to T09's graph area once the graph exists, not before.

**Decision (2026-11-12): Tesla `plan` and `construction` sites count as coming soon**
(`exists = soon`), although PlugShare does not list them. With them, the longest highway gap is
230 km (Zalim km 542 → As Sayl As Saghir km 772).

## What was found

- **The highway gap, after the PlugShare screenshots (2026-11-12).** OSM, EVIQ and
  supercharge.info showed nothing open between Al Quwayiyah (km 171) and Taif (km 764).
  PlugShare adds DC sites at SASCO Tibrak (km 99), Al Quwayiyah (km 157, wrench icon),
  SASCO Zalim (km 542, one with a wrench icon), As Sayl As Saghir (km 772) and SASCO Ash
  Shara'i (km 845, wrench icon). The Electromin in Al Quwayiyah town shows as a green (AC) pin.
  The longest gap is now:

  | Chargers counted | Longest gap |
  | --- | --- |
  | Open DC only (no wrench) | Tibrak km 99 → Zalim km 542: **443 km** |
  | Plus wrench / coming soon | Al Quwayiyah km 157 → Zalim km 542: **385 km** |
  | Plus Tesla `plan` sites | Zalim km 542 → As Sayl As Saghir km 772: **230 km** |

  The prototype car (75 kWh, 0.17 kWh/km) covers about 400 km between 100 % and the 10 %
  reserve at the best temperature, and about 365 km at 45 °C (φ = 1.09 with the sourced T07
  numbers; the prototype's placeholder φ = 1.30 gave about 305 km). So with coming-soon
  chargers the 385 km leg is possible only in cool hours (the full car uses 96 % leaving at
  14:00 on a 31–46 °C day, 89 % leaving at 03:00), which is exactly the effect the project
  studies; `tests/test_counterexample.py` uses this gap. These numbers depend on the hand
  check (status and power of each site).
- **Tesla's planned sites fill exactly that gap:** Halaban (km 244), Al Humiyat (km 458) and Zalim
  (km 538), all `plan` on supercharge.info, are in `candidates.csv` with `listed_status = plan`.
- **Decision (2026-11-12): coming-soon stations are included in the experiments as chargers.**
  Mark them `exists = soon`; `chargers.csv` keeps them with `status = coming soon`, so an
  experiment can still run on open chargers only by filtering that column.
- **Mis-tagged OSM entries.** In Arabic, شحن means both "charging" and "shipping", and some
  OSM entries are car-shipping firms or warehouses: Al-Bassami (`osmn4424783792` at Makkah,
  `osmn7272376161`, `osmn7273175068` in Riyadh) and Aramex (`osmn4375537390`). Expect `exists = no`.
- **No power in OSM.** None of the 34 Electromin entries has a power or socket tag, so all
  power values must come from the hand check. EVIQ's page gives no per-site power either.
  supercharge.info gives 250 kW for the open Tesla sites.
- **Possible duplicates** (within 150 m) are flagged in `notes`. Some are real separate chargers:
  Al Nakheel Mall (Riyadh) has both EVIQ and Tesla, and so does Al Yasmin Mall / Al Ajawad (Jeddah).

## Sources and licences

- OpenStreetMap via the Overpass API. © OpenStreetMap contributors, ODbL. The report must
  credit OSM.
- supercharge.info, the `allSites` list behind its map. We keep only the 14 Saudi sites.
- EVIQ, the site list embedded in <https://www.eviq.sa/en/locations> (one page, read once).
- Route: the OSRM public demo server (OSM data).
- Step 3 is done by hand in a browser. Nothing is scraped from PlugShare or Google Maps.

## What is left

- Step 3: the hand check of 81 rows, plus any missing highway chargers.
- With open chargers only, the real graph has no Riyadh–Jeddah plan (a 443 km gap). Results depend on the coming-soon sites.
- Decide with Mohammed what to do about the gap if the hand check confirms it.
