"""A* with h2 must give exactly the UCS cost; h2 must never overestimate
and must be consistent on every generated step."""
import random
import time
import _path  # noqa: F401  (puts src/ on the import path)
from planner import *

# These made-up graphs check the algorithm, not the real model, so they keep
# whole-percent battery steps (0.1 % makes UCS here about 50x slower; the
# 0.1 % run of test_optimality also passes, see docs/T13-h2-correctness.md).
# Pass a step to override, e.g. "python tests/test_optimality.py 0.1".
import sys  # noqa: E402
set_battery_steps(round(1 / float(sys.argv[1])) if len(sys.argv) > 1 else 1)

random.seed(7)
N = 60
same = mismatch = feasible = 0
viol_total = 0
prune_bad = 0
admissible_bad = 0
ucs_exp = astar_exp = 0
t_ucs = t_astar = 0.0

for trial in range(N):
    n = random.randint(5, 10)
    names = [f"n{i}" for i in range(n)]
    g = Graph()
    # a random chain so the graph is connected, plus random shortcuts
    for i in range(n - 1):
        g.add_road(names[i], names[i + 1], random.randint(60, 220))
    for _ in range(random.randint(1, n)):
        a, b = random.sample(names, 2)
        g.add_road(a, b, random.randint(60, 300))
    g.chargers = set(random.sample(names[:-1], random.randint(1, n - 2)))
    Tfun = diurnal(random.uniform(10, 32), random.uniform(33, 48),
                   coolest_hour=random.uniform(3, 7),
                   hottest_hour=random.uniform(13, 16))
    start, goal = names[0], names[-1]
    b0 = random.choice([60, 80, 100])
    t0 = random.randint(0, 23) * 60
    h = make_h2(g, goal)
    drive_cost.cache_clear(); charge_time.cache_clear()

    s = time.time()
    u = search(g, start, goal, b0, t0, Tfun, ZERO_H, allow_wait=True)
    t_ucs += time.time() - s
    s = time.time()
    a = search(g, start, goal, b0, t0, Tfun, h, allow_wait=True,
               check_consistency=True)
    t_astar += time.time() - s

    # plain UCS with NO pruning: checks the dominance shortcut loses nothing
    plain = search(g, start, goal, b0, t0, Tfun, ZERO_H, allow_wait=True,
                   dominance=False)
    if plain["cost"] != u["cost"]:
        print("PRUNING CHANGED THE ANSWER", trial, plain["cost"], u["cost"])
        prune_bad += 1

    print(f'{trial:2d} n={n} UCS={u["cost"]} A*={a["cost"]} plain={plain["cost"]} '
          f'exp UCS={u["expansions"]} A*={a["expansions"]} plain={plain["expansions"]}', flush=True)
    viol_total += a["violations"]
    ucs_exp += u["expansions"]
    astar_exp += a["expansions"]
    if u["cost"] == a["cost"]:
        same += 1
    else:
        mismatch += 1
        print("MISMATCH", trial, u["cost"], a["cost"])
    if u["cost"] is not None:
        feasible += 1
        # admissibility at the start state
        if h(start, b0) > u["cost"] + 1e-9:
            admissible_bad += 1

print(f"{N} random graphs ({feasible} with a feasible plan)")
print(f"  A* cost == UCS cost : {same}/{N}   mismatches: {mismatch}")
print(f"  pruning changed the optimal cost : {prune_bad}")
print(f"  h2 overestimates at start : {admissible_bad}")
print(f"  consistency violations on any step : {viol_total}")
print(f"  states expanded  UCS {ucs_exp:,}  vs  A* {astar_exp:,}"
      f"  ({100 * (1 - astar_exp / ucs_exp):.0f}% fewer)")
print(f"  total runtime    UCS {t_ucs:.1f}s  vs  A* {t_astar:.1f}s")

assert mismatch == 0 and prune_bad == 0, "A*, UCS and unpruned UCS must agree"
assert admissible_bad == 0 and viol_total == 0, "h2 must be admissible and consistent"
