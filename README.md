<div align="center">

# 🔋 Heat-Aware EV Trip Planning

### Waiting for the Cool Hours

**Exact, heat-aware trip planning for electric vehicles in hot climates.<br>
Plans over place × battery × clock time, and treats *waiting* as a real decision.**

[![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Planner deps](https://img.shields.io/badge/planner-zero%20dependencies-2ea44f)](src/planner.py)
[![Search](https://img.shields.io/badge/search-A*%20%2B%20admissible%20h₂-8A2BE2)](#-how-it-works)
[![Report](https://img.shields.io/badge/report-NeurIPS%202026%20template-B31B1B?logo=latex&logoColor=white)](report/main.pdf)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![KAUST CS 220](https://img.shields.io/badge/KAUST-CS%20220-0B6E4F)](#-authors)

[**📄 Report (PDF)**](report/main.pdf) ·
[**🚀 Quick start**](#-quick-start) ·
[**📊 Results**](#-results) ·
[**🔁 Reproduce**](#-reproducing-the-results) ·
[**📚 Cite**](#-citation)

</div>

---

## 🌡️ The problem

In the Gulf summer an EV uses more energy per kilometre (air-conditioning and battery cooling)
**and** fast chargers slow down in the heat. The same trip costs a different amount at 14:00
than at 22:00.

On the Riyadh → Jeddah highway (without Tesla's planned sites) there is a **381 km stretch with no
DC charger**. Our car's best-case range down to the 10 % reserve is **397 km**:

| Leave Al Quwayiyah at | 14:00 | 18:00 | 21:00 | **22:15** |
| :-- | :-: | :-: | :-: | :-: |
| Battery used on the 381 km stretch | 94.1 % | 92.2 % | 90.7 % | **89.9 %** |
| Keeps the 10 % reserve? | ❌ | ❌ | ❌ | ✅ |

A planner that cannot wait has **no safe plan** in the afternoon. Ours charges, **waits until
22:15**, and crosses. Hourly heat breaks the "arriving earlier is never worse" (FIFO) property
that exact EV planners rely on, so waiting has to be part of the search.

## ✨ Highlights

- 🧭 **Waiting as an action.** Drive, charge and wait over the state *(place, battery, clock time)*, with costs that depend on the hourly temperature.
- ⚡ **Exact and fast.** A\* with an admissible, consistent heuristic *h₂* and two pruning rules that stay safe without FIFO: the fastest plan in the model, in **0.12 s** (median).
- 🗺️ **Real data.** OpenStreetMap roads, **98** hand-checked DC fast chargers and hourly **ERA5** temperatures for a summer and a winter day.
- 🐍 **Zero-dependency planner.** [`src/planner.py`](src/planner.py) needs only the Python standard library.

## 📊 Results

**576 departures**: 6 trips × 24 departure hours × 2 days × 2 charger cases. Every plan is replayed
under the real temperatures.

| Planner | Heat model | Waits? | Safe | Below reserve | No plan |
| :-- | :-- | :-: | --: | --: | --: |
| **P1** heat-blind | assumes 25 °C | ❌ | 27.8 % | 416 | 0 |
| **P2** heat-aware | real hourly ERA5 | ❌ | 55.2 % | 0 | 258 |
| **P3** *(ours)* | real hourly ERA5 | ✅ | **99.8 %** | **0** | **1** |

<p align="center">
  <img src="docs/assets/fig_compare.png" alt="Share of departures with a safe plan, per planner and trip" width="900">
</p>

> [!NOTE]
> The one P3 exception (Jeddah → Dammam, winter, 14:00, without Tesla's planned sites) has **no
> safe plan within the 48-hour limit**. Because the search is exact, that is a property of the
> trip, not a miss by the planner.

<details>
<summary><b>⏳ When and why the planner waits</b> (Riyadh → Jeddah, without Tesla's planned sites)</summary>
<br>
<p align="center">
  <img src="docs/assets/fig_waits.png" alt="Waiting times at Al Quwayiyah by departure hour, summer and winter" width="900">
</p>

In summer, every departure from 04:00 to 19:00 waits at Al Quwayiyah until **22:15**, the first
hour at which the stretch can be crossed with the reserve. In winter the waits end at 07:45 or
09:45, when the cold night is over and the cabin heater needs less energy.
</details>

<details>
<summary><b>🗺️ The setting: roads, chargers and the afternoon heat</b></summary>
<br>
<p align="center">
  <img src="docs/assets/fig_network.png" alt="Road graph, 98 DC chargers, six cities and ERA5 temperature at 15:00" width="850">
</p>
</details>

<details>
<summary><b>🛡️ Robustness: heat effect at 50 %, 100 % and 150 %</b></summary>
<br>
<p align="center">
  <img src="docs/assets/fig_sensitivity.png" alt="Safe share of each planner when the heat effect is scaled" width="850">
</p>

The ranking P3 > P2 > P1 holds at every scale, and P3 finds a safe plan whenever one exists.
</details>

### ⚡ Search speed: A\* with *h₂* vs. uniform-cost search

| | States explored | Runtime |
| :-- | --: | --: |
| UCS (*h* = 0) | 179,486 | 12.50 s |
| **A\* with *h₂*** | **9,663** (−94.6 %) | **0.72 s** (≈17× faster) |

Same trip time on every run (means over 96 searches; per-trip numbers in the report, Table 3).

## 🧠 How it works

```mermaid
flowchart LR
    S(["state (v, b, t)"]) -->|"drive: energy uses φ(T) at the hours driven"| D(["(u, b − e, t + τ)"])
    S -->|"charge: power p(b, T) at the hours charging"| C(["(v, b′, t + Δ)"])
    S -->|"wait: no energy, moves the clock"| W(["(v, b, t + w)"])
```

- **Heuristic:**
  $h_2(v,b) = D(v) + \dfrac{\max\bigl(0,\ E_{\min}(v) - (b-r)\,B/100\bigr)}{P_{\max}}$,
  the fastest remaining drive plus the least possible charging time. It never overestimates at
  any hour, so the first goal A\* pops is optimal.
- **Safe pruning:** at chargers, skip a state if an *earlier* visit with *at least as much*
  battery could simply wait until now; at road junctions, only if the *same* place at the *same*
  time already had at least as much battery.
- **Car:** 75 kWh, 0.17 kWh/km at 110 km/h, 150 kW peak charging, start at 90 %, keep a 10 % reserve.

Full model, proofs and limitations: [**the report**](report/main.pdf).

## 🚀 Quick start

```bash
git clone https://github.com/TurkiOS/heat-aware-ev-trip-planning.git
cd heat-aware-ev-trip-planning

# The planner needs only Python 3 (no packages).
python3 experiments/real_trip.py --no-tesla-planned
```

Riyadh → Jeddah on 23 July 2025, leaving at 14:00, without Tesla's planned sites (under a second):

```text
  P1: planned 10.00 h, replayed 10.00 h, lowest battery 6.6 % -> unsafe (lowest 6.6 %); 3 charges, 0 waits
  P2: no plan (177 states, 0.0 s)
  P3: planned 16.00 h, replayed 16.00 h, lowest battery 10.1 % -> safe; 3 charges, 3 waits; 3,753 states, 0.1 s
    15:45  km  147  charge  53.5 -> 100 %   30 min  44.3 C  ... Al Quwayiyah
    16:15  km  147  wait   120 min              44.0 C  ... Al Quwayiyah
    18:15  km  147  wait   120 min              42.1 C  ... Al Quwayiyah
    20:15  km  147  wait   120 min              37.1 C  ... Al Quwayiyah
    01:30 +1d  km  528  charge  10.1 ->  90 %   30 min  32.7 C  ... Zalim
    04:45 +1d  km  820  charge  22.1 ->  50 %   15 min  31.8 C  ... Makkah
    06:00 +1d  km  926  arrive with 25.2 %
```

More options:

```bash
python3 experiments/real_trip.py --trip jeddah-dammam --all-hours   # any trip, every departure hour
python3 experiments/real_trip.py --no-tesla-planned                 # Case B: without Tesla's planned sites
```

## 🔁 Reproducing the results

The processed data is in the repository, so the experiments run without downloading anything.
Figures need the plotting packages:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

| Step | Command | Produces | Time* |
| :-- | :-- | :-- | --: |
| 1. All 576 departures × 3 planners | `.venv/bin/python experiments/scenarios.py --jobs 2` | `experiments/results/scenarios_0.1.csv`, Table 2 | ~5 min |
| 2. Search speed (A\* vs UCS) | `.venv/bin/python experiments/search_speed.py` | `experiments/results/search_speed.csv`, Table 3 | ~20 min |
| 3. Heat-model sensitivity | `.venv/bin/python experiments/sensitivity.py` | `experiments/results/sensitivity.csv`, `figures/fig_sensitivity.*` | ~3× step 1 |
| 4. Figures | `.venv/bin/python experiments/fig_compare.py` (and `fig_waits.py`, `fig_network.py`, …) | `figures/*.pdf`, `figures/*.png` | seconds–1 min |
| 5. Consistency gate | `.venv/bin/python experiments/gate.py` | `experiments/results/gate.txt` | ~15 min |
| 6. Report | `cd report && latexmk -pdf main.tex` | `report/main.pdf` | seconds |

<sub>*One laptop core (Intel Core i5-1155G7, 8 GB). `scenarios.py --jobs 2` uses up to about 3 GB of RAM per process.</sub>

<details>
<summary><b>🧪 Tests</b></summary>

```bash
python3 tests/test_counterexample.py   # 385 km gap in summer: P2 finds no plan, P3 waits (instant)
python3 tests/test_optimality.py       # 60 random graphs: A* with h2 = UCS (a few seconds)
python3 tests/test_corridor.py         # made-up 950 km corridor, every hour, summer and winter
python3 tests/test_temperature.py      # ERA5 temperature tables
python3 tests/test_roadgraph.py        # real road graph + chargers, Riyadh-Jeddah (~2 min)
python3 tests/test_real_trip.py        # P1, P2, P3 plan and replay a real summer trip (~1 min)
python3 tests/test_h2_real.py          # A* = UCS on the real graph, 48 departures (~3 min)
```

Each test exits with an error if a check fails. The battery is tracked in 0.1 % steps
(`planner.BATTERY_STEPS = 10`); `python3 tests/test_optimality.py 0.1` runs the random-graph
check at that resolution.
</details>

<details>
<summary><b>🛰️ Rebuilding the data from scratch</b> (optional)</summary>

| Data | Script | Source |
| :-- | :-- | :-- |
| Road graph | `data/roads/build_graph.py` | OpenStreetMap via the Overpass API |
| Chargers | `data/chargers/chargers.py fetch` | OpenStreetMap, EVIQ, supercharge.info; checked by hand on PlugShare and Google Maps |
| Temperatures | `data/temperature/era5.py` | ERA5 via the Copernicus Climate Data Store |

ERA5 needs a free [Copernicus CDS](https://cds.climate.copernicus.eu/) account. Put your key in
`.cdsapirc` at the repository root. It is git-ignored; never commit it.
</details>

## 📁 Repository layout

```text
heat-aware-ev-trip-planning/
├── src/               planner.py (A*, h2, pruning, P1/P2/P3), roadgraph.py, temperature.py
├── experiments/       scenarios, search speed, sensitivity, figures, consistency gate
│   └── results/       CSV output of every run
├── data/              trips, cities, chargers, road graph, ERA5 tables (raw + processed)
├── figures/           every figure and table in the report (PDF + PNG)
├── tests/             correctness checks (optimality, counterexample, real graph)
├── report/            NeurIPS-style report: main.tex, main.bib, main.pdf
├── presentation/      slide deck (build_deck.js → heat_aware_ev_talk.pptx)
└── docs/              design notes and a log for every project task
```

## ⚠️ Limitations

Temperatures are known in advance (a real system would use forecasts), the heat model comes
from two field studies, the car drives at a fixed 110 km/h, and chargers have no queues.
See Section 6 of the [report](report/main.pdf).

## 📚 Citation

```bibtex
@techreport{alsuhaibani2026heataware,
  title       = {Heat-Aware {EV} Trip Planning: Waiting for the Cool Hours},
  author      = {Alsuhaibani, Turki and Balkhair, Mohammed},
  institution = {King Abdullah University of Science and Technology (KAUST)},
  type        = {CS 220 course project report},
  year        = {2026},
  url         = {https://github.com/TurkiOS/heat-aware-ev-trip-planning}
}
```

## 👥 Authors

**Turki Alsuhaibani** and **Mohammed Balkhair**, KAUST. CS 220 course project.

## 🙏 Data and license

- Road data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors, available under the Open Database License (ODbL).
- Contains modified Copernicus Climate Change Service information 2025 (ERA5, via the Copernicus Climate Data Store).
- Code released under the [MIT License](LICENSE).
