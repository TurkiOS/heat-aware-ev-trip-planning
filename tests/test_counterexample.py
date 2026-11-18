"""The motivating example: one long gap between chargers on a summer day.

The gap is 385 km, the longest gap on the real Riyadh-Jeddah corridor when
coming-soon chargers count (Al Quwayiyah km 157 -> Zalim km 542, see
docs/T10-chargers.md). With the sourced heat numbers (T07) the full car
cannot cross it leaving at 14:00, but can after waiting for the night.
(With the prototype's placeholder numbers a 320 km gap was enough; with the
real highway penalty, +8.5 % at 44 C, a 320 km leg fits at any hour.)
"""
import _path  # noqa: F401  (puts src/ on the import path)
from planner import *

summer = diurnal(31, 46)

g = Graph()
GAP_KM = 385
g.add_road("A", "B", GAP_KM)   # one long gap between chargers
g.chargers = {"A"}
h = make_h2(g, "B")
t0 = 14 * 60                   # 14:00, car full at charger A

print("Temperature at 14:00: %.1f C, at 21:00: %.1f C, at 03:00: %.1f C"
      % (summer(14 * 60), summer(21 * 60), summer(27 * 60)))
for hour in [14, 18, 21, 23, 27]:
    used = drive_cost(GAP_KM, g.edges["A"][0][2], hour * 60, summer) / BATTERY_STEPS
    print(f"  leave at {hour % 24:02d}:00 -> uses {used:g}% "
          f"({'OK' if 100 - used >= RESERVE else 'too much'})")

no_wait = search(g, "A", "B", 100, t0, summer, h, allow_wait=False)
with_wait = search(g, "A", "B", 100, t0, summer, h, allow_wait=True)
print("\nNo-wait planner (P2):", "NO PLAN" if no_wait["cost"] is None else no_wait)
print("Our planner (P3):    cost %d min, plan %s"
      % (with_wait["cost"], with_wait["plan"]))

assert no_wait["cost"] is None, "the no-wait planner should find no plan"
assert any(kind == "wait" for kind, _ in with_wait["plan"]), "our planner should wait"
