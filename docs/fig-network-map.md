# Fig. 1 — The whole network on one map

**Status:** done (on branch `fig-network-map`, built on top of T17)
**Last updated:** 2026-11-24

## What it is

One map with everything the experiment runs on, for the start of the report: the 10 cities, the road graph of all 12 trips, all 98 DC chargers, the long stretches without a charger, and the summer heat.

![network](../figures/fig_network.png)

```bash
.venv/bin/python experiments/fig_network.py      # a few seconds
```

## What is on it

| Layer | Data | Source |
| --- | --- | --- |
| Background colour | air temperature on 23 July 2025 at 15:00 (the summer day's hottest hour), inside Saudi Arabia only | ERA5 (T08, T17 area 16–29.5° N, 35.5–50.5° E; the far north and the Gulf edge are outside it) |
| Border | Saudi Arabia, simplified | OpenStreetMap via osmnx, saved once to `data/maps/saudi_arabia.geojson` |
| Grey lines | road graph: OSM motorway and trunk roads of all 12 trips | T09, T17 (`data/processed/edges.csv`) |
| Black dots | 80 open DC chargers | T10, T17 (`data/chargers/chargers.csv`) |
| White dots | 12 DC chargers coming soon (used in both cases) | same |
| Blue diamonds | Tesla's 6 planned sites (case A only); two are in Riyadh and one in Makkah, under the city squares | same |
| Black squares | the 10 cities | `data/cities.csv` |
| Black dashes | every stretch of 370 km or more without a DC charger that a trip must cross | computed (below) |

**How the stretches are found.** For each trip and each charger case, take the route from charger to charger whose longest leg is shortest (as `scenarios.longest_gap`). Every leg of 370 km or more is drawn along its road with its length. The car's range from 100 % to the 10 % reserve is 397 km at the best temperature. Stretches that run along much of the same road are drawn once. This applies to Makkah → Abha (655 km) and Jeddah → Jazan (694–698 km) along the coast, which are labelled "655–698 km".

| Stretch | km | Cases | What it means |
| --- | ---: | --- | --- |
| Riyadh → Dammam | 381 | A and B | crossable only near the best temperature: P3 waits on the Dammam trips, P1 goes below the reserve, P2 often has no plan |
| Al Quwayiyah → Zalim | 381 | B only | Tesla's planned Halaban and Al Humiyat sites close it in case A |
| Madinah → Hail | 418 | A and B | longer than the range: Jeddah → Hail impossible |
| Makkah → Abha, Jeddah → Jazan (coast) | 655–698 | A and B | Abha and Jazan trips impossible |
| North of Jeddah → Tabuk | 946 | A and B | Jeddah → Tabuk impossible |
| Buraydah → Hail → Tabuk | 1,055 | A and B | Riyadh → Tabuk impossible |

## What it shows

- **The heat is in the interior.** At 15:00 the inland roads are at 43–45 °C (Riyadh 44.1, Al Quwayiyah 44.4, Zalim 43.1, halfway to Dammam 44.4), while the Red Sea coast is cooler (Jeddah 36.9, Jazan 32.3). The two 381 km stretches that decide our results both run through the hottest part.
- **The chargers are in the cities and along Riyadh–Makkah.** Away from them there are long empty stretches. Two of them (381 km) are just inside the car's range, which is exactly where heat and waiting matter. The others are longer than the range, so those trips are impossible today.
- **Tesla's planned sites sit inside one of the two 381 km stretches.** That is the whole difference between case A and case B.

## Checked by eye

No overlapping labels. The temperature is clipped to the border. Zalim's open charger is drawn on top of its Tesla diamond. The counts in the legend (80, 12, 6) match `chargers.csv`. The stretch lengths match `fig_trips` and the T17 doc.
