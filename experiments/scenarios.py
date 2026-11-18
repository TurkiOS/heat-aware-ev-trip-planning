"""
The two charger cases on the real Riyadh-Jeddah corridor, side by side.

    python experiments/scenarios.py                  # 0.1 % battery steps (default)
    python experiments/scenarios.py --battery-step 1

  Case A, all chargers:          open + coming soon, Tesla's planned sites included
  Case B, without Tesla planned: open + coming soon, Tesla's six planned sites
                                 left out, so the 385 km gap (Al Quwayiyah -> Zalim)
                                 is back

For each case, ERA5 day (summer, winter) and departure hour (0-23), P1, P2
and P3 plan Riyadh -> Jeddah and every plan is replayed under the real
temperatures (as in real_trip.py). Every run goes to
experiments/results/scenarios_<step>.csv, and a summary is printed.
Takes about three minutes at 0.1 %.
"""
import argparse
import csv
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import planner  # noqa: E402
from planner import make_h2  # noqa: E402
from real_trip import B0, drop_tesla_planned, plan_all, verdict  # noqa: E402
from roadgraph import climate, load_graph  # noqa: E402

CASES = {"A": "all chargers", "B": "without Tesla planned"}
COLS = ["case", "day", "battery_step", "depart_hour", "planner", "planned_h", "replayed_h",
        "lowest_pct", "verdict", "waits", "wait_min", "charges", "states", "seconds"]


def run(step):
    planner.set_battery_steps(round(1 / step))
    rows = []
    for case in CASES:
        g, info = load_graph()
        if case == "B":
            drop_tesla_planned(g, info)
        h = make_h2(g, info["destination"])
        for day in ("summer", "winter"):
            clim = climate(info, day)
            for hour in range(24):
                res = plan_all(g, info, clim, hour * 60, h)
                for name, p in res.items():
                    row = dict(case=case, day=day, battery_step=step, depart_hour=hour,
                               planner=name, verdict=verdict(p), states=p["expansions"],
                               seconds=round(p["seconds"], 2))
                    if p["plan"] is not None:
                        r = p["replay"]
                        row.update(planned_h=round(p["cost"] / 60, 2),
                                   replayed_h=round(r["time"] / 60, 2), lowest_pct=r["lowest"],
                                   waits=sum(1 for k, _ in p["plan"] if k == "wait"),
                                   wait_min=sum(w for k, w in p["plan"] if k == "wait"),
                                   charges=sum(1 for k, _ in p["plan"] if k == "charge"))
                    rows.append(row)
            print(f"  case {case} ({CASES[case]}), {day}: done")
    return rows


def summary(rows):
    print(f"\n{'case':<26} {'day':<7} | {'P1 safe':>7} {'P1 unsafe':>9} {'P1 no plan':>10} | "
          f"{'P2 plan':>7} | {'P3 plan':>7} {'P3 waits':>8} | {'P3 faster than P2':>17}")
    for case, label in CASES.items():
        for day in ("summer", "winter"):
            sel = [r for r in rows if r["case"] == case and r["day"] == day]
            by = {(r["depart_hour"], r["planner"]): r for r in sel}
            p1 = [by[(hr, "P1")]["verdict"] for hr in range(24)]
            p2 = [by[(hr, "P2")] for hr in range(24)]
            p3 = [by[(hr, "P3")] for hr in range(24)]
            faster = sum(1 for a, b in zip(p2, p3) if "planned_h" in a and "planned_h" in b
                         and b["planned_h"] < a["planned_h"])
            print(f"{case + ' ' + label:<26} {day:<7} | {p1.count('safe'):7d} "
                  f"{sum(v.startswith('unsafe') or v.startswith('STRANDED') for v in p1):9d} "
                  f"{p1.count('no plan'):10d} | {sum('planned_h' in r for r in p2):7d} | "
                  f"{sum('planned_h' in r for r in p3):7d} {sum(bool(r.get('waits')) for r in p3):8d} | "
                  f"{faster:17d}")
    print("(out of 24 departure hours each)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--battery-step", type=float, default=0.1)
    a = ap.parse_args()
    out = HERE / "results" / f"scenarios_{a.battery_step:g}.csv"
    out.parent.mkdir(exist_ok=True)
    print(f"Two charger cases, battery step {a.battery_step:g} %, start at {B0} %")
    s = time.time()
    rows = run(a.battery_step)
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    summary(rows)
    print(f"\nWrote {out.relative_to(HERE.parent)} ({len(rows)} runs, {time.time() - s:.0f} s)")


if __name__ == "__main__":
    main()
