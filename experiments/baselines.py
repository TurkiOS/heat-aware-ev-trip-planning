"""
Two realistic-driver baselines, on every trip where a plan can exist.

    .venv/bin/python experiments/baselines.py            # about a minute

P1 and P2 are algorithm baselines. A sensible human with an ordinary
(heat-blind) route planner would do better than P1, so these two model what
such a driver does, using only what that driver knows (no hourly
temperature model):

  B1 "fill up"         plans like P1 (assumes 25 C, no waiting) but charges
                       to 100 % at every stop it makes
  B2 "travel at night" B1, plus the common summer rule: a departure between
                       06:00 and 19:00 waits at home and leaves at 20:00.
                       Drivers do not use the rule in winter, so on the
                       winter day B2 is B1.

Every plan is replayed under the real ERA5 temperatures, as for P1-P3.
Trip time counts from the departure the driver wanted, so B2's wait at home
is included. Writes experiments/results/baselines_0.1.csv (same columns as
scenarios_0.1.csv, planners B1 and B2).
"""
import csv
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import planner  # noqa: E402
from planner import make_h2, search, simulate  # noqa: E402
from real_trip import B0, FLAT_25, drop_tesla_planned, verdict  # noqa: E402
from roadgraph import climate, load_graph  # noqa: E402
from scenarios import CASES, COLS, DAYS  # noqa: E402

STEP = 0.1
TRIPS = ["riyadh-madinah", "makkah-buraydah", "riyadh-jeddah", "dammam-buraydah",
         "madinah-dammam", "jeddah-dammam"]          # the six possible trips (T17)
NIGHT_FROM, NIGHT_TO = 6, 20                         # B2: 06:00-19:00 leave at 20:00


def fill_up_plan(g, info, t0, clim, h):
    """B1 at clock time t0: the heat-blind plan with every charge to 100 %."""
    keep = planner.CHARGE_TARGETS
    planner.CHARGE_TARGETS = [100]
    try:
        s = time.time()
        p = search(g, info["origin"], info["destination"], B0, t0, FLAT_25, h=h,
                   allow_wait=False, dominance="fifo")
        p["seconds"] = time.time() - s
    finally:
        planner.CHARGE_TARGETS = keep
    p["replay"] = (simulate(g, p["plan"], info["origin"], B0, t0, clim)
                   if p["plan"] else None)
    return p


def row(trip, case, day, hour, name, p, home_wait=0):
    r = dict(trip=trip, case=case, day=day, battery_step=STEP, depart_hour=hour, planner=name,
             verdict=verdict(p), states=p["expansions"], seconds=round(p["seconds"], 2))
    if p["plan"] is not None:
        rep = p["replay"]
        r.update(planned_h=round((p["cost"] + home_wait) / 60, 2),
                 replayed_h=round((rep["time"] + home_wait) / 60, 2), lowest_pct=rep["lowest"],
                 waits=int(home_wait > 0), wait_min=home_wait,
                 charges=sum(1 for k, _ in p["plan"] if k == "charge"))
    return r


def main():
    planner.set_battery_steps(round(1 / STEP))
    rows, start = [], time.time()
    for trip in TRIPS:
        for case in CASES:
            g, info = load_graph(trip)
            if case == "B":
                drop_tesla_planned(g, info)
            h = make_h2(g, info["destination"])
            for day in DAYS:
                clim = climate(info, day)
                b1 = {hr: fill_up_plan(g, info, hr * 60, clim, h) for hr in range(24)}
                for hr in range(24):
                    rows.append(row(trip, case, day, hr, "B1", b1[hr]))
                    if day == "summer" and NIGHT_FROM <= hr < NIGHT_TO:
                        rows.append(row(trip, case, day, hr, "B2", b1[NIGHT_TO],
                                        home_wait=(NIGHT_TO - hr) * 60))
                    else:
                        rows.append(row(trip, case, day, hr, "B2", b1[hr]))
            print(f"  {trip:<16} case {case} done", flush=True)
    out = HERE / "results" / "baselines_0.1.csv"
    with out.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {out.relative_to(HERE.parent)} ({len(rows)} runs, {time.time() - start:.0f} s)")
    for name in ("B1", "B2"):
        sel = [r for r in rows if r["planner"] == name]
        safe = sum(r["verdict"] == "safe" for r in sel)
        unsafe = sum(r["verdict"].startswith(("unsafe", "STRANDED")) for r in sel)
        print(f"{name}: safe {safe}/{len(sel)}, below reserve {unsafe}, "
              f"no plan {len(sel) - safe - unsafe}")


if __name__ == "__main__":
    main()
