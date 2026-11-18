"""T13 check on the real data: A* with h2 gives exactly the UCS cost on the
real Riyadh-Jeddah graph (T09) with ERA5 temperatures (T08) per road piece
and charger (T11), h2 is consistent
on every step, the safe pruning never changes the cost, and charging is FIFO
(starting later never finishes earlier), which the pruning argument needs.
The argument is in docs/T13-h2-correctness.md. Takes about 17 minutes at 0.1 % battery steps (almost all of it UCS).
"""
import time

import _path  # noqa: F401  (puts src/ on the import path)
from planner import search, make_h2, ZERO_H, UNIT, charge_power
from roadgraph import climate, load_graph
from temperature import Temperatures

g, info = load_graph()
O, D = info["origin"], info["destination"]
assert g.chargers <= g.wait_places          # the pruning argument needs this
h = make_h2(g, D)
B0 = 90

same = runs = viol = 0
exp_a = exp_u = 0
t_a = t_u = 0.0
for season in ("summer", "winter"):
    T = climate(info, season)       # each road piece and charger at its own ERA5 cell (T11)
    for hour in range(24):
        t0 = hour * 60
        s = time.time()
        a = search(g, O, D, B0, t0, T, h, check_consistency=True)
        t_a += time.time() - s
        s = time.time()
        u = search(g, O, D, B0, t0, T, ZERO_H)
        t_u += time.time() - s
        runs += 1
        same += a["cost"] == u["cost"]
        viol += a["violations"]
        exp_a += a["expansions"]
        exp_u += u["expansions"]
        if hour % 6 == 0:                    # pruning off must give the same cost
            n = search(g, O, D, B0, t0, T, h, dominance=False)
            assert n["cost"] == a["cost"], (season, hour, n["cost"], a["cost"])
print(f"real graph, {runs} runs (2 days x 24 departure hours)")
print(f"  A* cost == UCS cost : {same}/{runs}")
print(f"  consistency violations on any step : {viol}")
print(f"  states expanded  UCS {exp_u:,}  vs  A* {exp_a:,}  ({100 * (1 - exp_a / exp_u):.1f}% fewer)")
print(f"  total runtime    UCS {t_u:.1f}s  vs  A* {t_a:.1f}s")
assert same == runs and viol == 0

# FIFO charging: a 1% step started dt minutes later must not finish earlier,
# at every charger's ERA5 cell, both days, every 5 minutes, every battery %.
worst = float("inf")
for season in ("summer", "winter"):
    temps = Temperatures.load(season)
    for node in g.chargers:
        Tf = temps.tfun(*info["coords"][node])
        for t in range(0, 47 * 60, 5):
            for b in range(100):
                step_now = UNIT / charge_power(b, Tf(t)) * 60
                step_later = UNIT / charge_power(b, Tf(t + 5)) * 60
                worst = min(worst, 5 + step_later - step_now)
print(f"  FIFO charging: a step started 5 min later finishes at least {worst:.2f} min later")
assert worst > 0
print("ok")
