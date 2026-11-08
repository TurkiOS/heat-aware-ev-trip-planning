import _path  # noqa: F401  (puts src/ on the import path)
from planner import *

summer = diurnal(31, 46)

g = Graph()
g.add_road("A", "B", 320)      # one long gap between chargers
g.chargers = {"A"}
h = make_h2(g, "B")
t0 = 14 * 60                   # 14:00, car full at charger A

print("Temperature at 14:00: %.1f C, at 21:00: %.1f C, at 03:00: %.1f C"
      % (summer(14 * 60), summer(21 * 60), summer(27 * 60)))
for hour in [14, 18, 21, 23, 27]:
    used = drive_cost(320, g.edges["A"][0][2], hour * 60, summer)
    print(f"  leave at {hour % 24:02d}:00 -> uses {used}% "
          f"({'OK' if 100 - used >= RESERVE else 'too much'})")

no_wait = search(g, "A", "B", 100, t0, summer, h, allow_wait=False)
with_wait = search(g, "A", "B", 100, t0, summer, h, allow_wait=True)
print("\nNo-wait planner (P2):", "NO PLAN" if no_wait["cost"] is None else no_wait)
print("Our planner (P3):    cost %d min, plan %s"
      % (with_wait["cost"], with_wait["plan"]))

assert no_wait["cost"] is None, "the no-wait planner should find no plan"
assert any(kind == "wait" for kind, _ in with_wait["plan"]), "our planner should wait"
