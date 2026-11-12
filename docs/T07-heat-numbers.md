# T07 — Real heat numbers

**Status:** done (one number is an assumption, marked below; Turki to review)
**Last updated:** 2026-11-13

## What it is

The prototype used made-up heat numbers. This task replaces them with sourced ones in `src/planner.py`.

**Done when:** every number has a source and the tests still pass.

## Steps

| # | Step | Status |
| --- | --- | --- |
| 1 | `_PHI` (energy multiplier) from Hamwi et al. 2022, corrected to highway speed (T04) | Done |
| 2 | `charge_power(b, T)` heat slowdown from HBKU 2026, ABB and INL | Done; HBKU from the abstract only |
| 3 | Check vehicle numbers against Iora & Tribioli 2019 | Done; base consumption agrees within 4 % |
| 4 | Source and page for every number as a code comment | Done (HBKU has no page, see below) |
| 5 | Rerun the three tests | Done; all pass (the counterexample now uses the real 385 km gap) |

## The new model

**Driving energy, `phi(T)`** (1.0 at 20–25 °C):

| T (°C) | 0 | 10 | 15 | 20–25 | 30 | 35 | 40 | 44 | 45 | 50 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| new φ | 1.177 | 1.089 | 1.044 | 1.000 | 1.014 | 1.039 | 1.065 | 1.085 | 1.090 | 1.106 |
| prototype φ | 1.25 | 1.12 | 1.05 | 1.00 | 1.06 | 1.13 | 1.22 | ≈1.28 | 1.30 | 1.40 |

- **Hot side.** This is the shape of Hamwi et al. 2022 (Table 5, p. 10). Their figures are city trips with speed not recorded (p. 5), and their Wh/km rises 37 % from 25 °C to 44 °C.
  We scale that shape so φ(44 °C) = 1.085: the midpoint of the +5–12 % highway penalty chosen in T04 (Grading Essentials).
  The value is `HOT_PENALTY_44`.
- **Cold side.** Iora & Tribioli 2019 (Eq. 7, p. 6) model the auxiliary load as 6 kW at −15 °C, falling linearly to 0.2 kW at 20 °C.
  The extra load above 0.2 kW is divided by the base driving power at 110 km/h, 18.7 kW.
  Their car has a resistive heater, so this side is conservative. It matters only on the winter day (12–24 °C).

**Charging power, `charge_power(b, T)` = vehicle curve × `charger_derate(T)`:**

- **Vehicle curve.** 150 kW below 80 %, falling linearly to 40 kW at 100 % (unchanged).
  INL/MIS-16-38450 (pp. 1–2, 15–16) fast-charged four Leafs at 0, 25 and 50 °C. At 50 °C, total charge time was not clearly slower than at 25 °C: mixed in the first round, slightly faster in the second. At 0 °C it was clearly slowest.
  So the vehicle side does not depend on T in our range.
- **Charger derating.** 1.0 up to 40 °C, the ABB Terra 360 data sheet (doc. 9AKK108468A2521, p. 2: "de-rating characteristic applies from 40 °C").
  It then falls linearly to 86/169 = 0.51 at 50 °C and stays there. The 0.51 comes from HBKU 2026: the same session took 86 min in winter and 169 min in extreme summer.

| T (°C) | ≤ 40 | 42 | 44 | 46 | 48 | ≥ 50 |
| --- | --- | --- | --- | --- | --- | --- |
| derate | 1.00 | 0.90 | 0.80 | 0.71 | 0.61 | 0.51 |

(The prototype used `max(0.5, 1 − 0.03·(T − 35))`: 0.85 at 40 °C, 0.70 at 45 °C.)

`set_heat_model(hot_penalty_44=…, derate_start_c=…, derate_full_c=…, derate_min=…)` changes these numbers and clears the caches, for T16's sensitivity test.
h₂ stays admissible: `PHI_MIN` is still 1.0 and derating only lowers power below `P_MAX_KW`.

## Sources checked (2026-11-13)

| Number | Source | Where |
| --- | --- | --- |
| Wh/km 131/139/153/168/182/191 at 25/30/35/40/45/50 °C | Hamwi, Rushby, Mahdy, Bahaj 2022, Energies 15:3178 | Table 5, p. 10 (also Fig. 7) |
| Minimum 130 Wh/km at 22.8 °C | Hamwi 2022 | Sec. 4.3, p. 8, Fig. 6 |
| Speed not recorded (city/commute trips) | Hamwi 2022 | Sec. 3, p. 5; future work p. 12 |
| +5–12 % highway penalty at 44 °C | Our T04 gap statement (Notion, Grading Essentials) | — |
| Aux load 6 kW at −15 °C → 0.2 kW at 20 °C, linear | Iora & Tribioli 2019, WEVJ 10:2 | Eq. 7, p. 6; Sec. 3, p. 7 |
| Mass 1521 kg, Cd 0.28, A 2.3 m², η_tr 0.97 | Iora & Tribioli 2019 | Table 1, p. 5 |
| Rolling resistance 1.75·10⁻³ (0.0328 v + 4.575) | Iora & Tribioli 2019 | Table 1, p. 5; Eq. 1, p. 3 |
| Motor efficiency, peak 94.5 % | Iora & Tribioli 2019 | Table 2, p. 6 |
| Full power to 40 °C, derating above, operating to 55 °C | ABB Terra 360 UL data sheet 9AKK108468A2521 | p. 2, Environmental |
| 86 min (winter) vs 169 min (extreme summer); −35–40 kW near a 55 °C rectifier | Krama, Kamal, Sezer, Bayhan 2026, ECM:X 31:101960 | **Abstract only** |
| 50 °C ambient: not clearly slower than 25 °C | INL/MIS-16-38450 (2013 Leaf DCFC at temperature) | pp. 1–2; App. A pp. 15–16 |

## Check of the base consumption (step 3)

At 110 km/h and 25 °C, the Iora & Tribioli body model gives:

- Rolling: μ = 1.75·10⁻³ (0.0328·110 + 4.575) = 0.0143, so 0.0143 · 1521 kg · 9.81 · 30.6 m/s = 6.5 kW.
- Aerodynamic drag: ½ · 1.184 · 0.28 · 2.3 · 30.6³ = 10.9 kW.
- Drivetrain: 0.97 (transmission) × 0.945 (motor) × 0.988 (size coefficient) = 0.906.
- Total: (6.5 + 10.9) / 0.906 + 0.2 kW auxiliaries = 19.4 kW, which is **0.177 kWh/km**.

That is within 4 % of `BASE_KWH_PER_KM = 0.17`, so the value stays.
The battery (75 kWh) and the 150 kW charging limit are design choices for a modern long-range EV. Iora's Leaf has 24 kWh and Hamwi's Bolt 60 kWh.

## What changed in the results

| Test | Before (placeholder numbers) | After |
| --- | --- | --- |
| Counterexample | 320 km gap: P2 no plan, P3 waits 5 h | 320 km now fits at any hour (80 % used at 14:00). The test uses the real **385 km** gap (Al Quwayiyah → Zalim, T10): 96 % used leaving at 14:00, 90 % at 03:00. P2 has no plan; P3 waits 9.75 h and arrives after 795 min. |
| 60 random graphs | A* = UCS 60/60 | A* = UCS 60/60, 0 h₂ violations, 76 % fewer states |
| Made-up corridor, summer | P1 safe 0/24, P2 15/24, P3 waits in 9/24 | P1 safe 10/24 (14 below reserve), P2 24/24, **P3 never waits** |
| Made-up corridor, winter | P1 safe 15/24 | P1 safe 17/24, P2 and P3 24/24 |

**What this means.** With highway-corrected numbers, heat costs about 8.5 % range at 44 °C instead of 30 %.
So waiting only pays when a gap is longer than about 365 km (90 % of 75 kWh at φ ≈ 1.09). Below that, P2 already works.
The made-up corridor's longest gap is 300 km, so it no longer shows waiting. The real corridor has a 385 km gap if coming-soon chargers count, and a 443 km one if only open chargers count (infeasible at any hour).
So the result now depends on the real charger list (T10) and on T16's sensitivity test over `HOT_PENALTY_44` and the derating numbers.

## What is left

- **HBKU page numbers:** ScienceDirect blocked the full text. Open it from campus (it is open access, CC BY) and add the page or figure numbers for 86/169 min. Also check the ambient temperature of the 169 min session and the charger rating.
  If that ambient is not about 50 °C, change `DERATE_FULL_C`.
- Turki to review.
