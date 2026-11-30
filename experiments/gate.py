"""
T14 gate: is everything ready for the experiments (T15, T16)?

    python experiments/gate.py

1. Runs P1, P2 and P3 for every trip of data/trips.csv (6 trips since T18), every
   departure hour (00-23), the summer and the winter ERA5 day, and both
   charger cases of T11, and replays every plan in the simulator.
   Uses experiments/scenarios.py, so the runs are exactly T15's inputs.
2. Checks every run: no errors, every plan replayed, P2's and P3's plans
   (made with the real heat) replay safely in exactly the planned time, P1
   has a plan unless the trip is impossible for everyone (no charger close
   enough; reported, not an error), and P3 is never slower than P2 and has a
   plan whenever P2 has one.
3. Checks the rerun reproduces experiments/results/scenarios_0.1.csv
   (everything except the seconds column).
4. A* = UCS on a few real-corridor trips, including case B, where P3 waits.
Writes the report to experiments/results/gate.txt.
"""
import contextlib
import csv
import io
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE))
import planner  # noqa: E402
from planner import ZERO_H, make_h2, search  # noqa: E402
from real_trip import B0, drop_tesla_planned  # noqa: E402
from roadgraph import climate, load_graph  # noqa: E402
import scenarios  # noqa: E402

RESULTS = HERE / "results"
SPOT = [("riyadh-jeddah", "A", "summer", 14), ("riyadh-jeddah", "A", "winter", 5),
        ("riyadh-jeddah", "B", "summer", 2), ("riyadh-jeddah", "B", "summer", 14),
        ("riyadh-jeddah", "B", "winter", 20), ("jeddah-dammam", "A", "summer", 14),
        ("riyadh-madinah", "B", "summer", 14)]

out = []


def say(s=""):
    print(s)
    out.append(s)


def check_runs(rows):
    problems = []
    by = {(r["trip"], r["case"], r["day"], r["depart_hour"], r["planner"]): r for r in rows}
    for trip, case, day, hr in [(t, c, d, h) for t in dict.fromkeys(r["trip"] for r in rows)
                                for c in scenarios.CASES for d in ("summer", "winter")
                                for h in range(24)]:
                p1, p2, p3 = (by.get((trip, case, day, hr, n)) for n in ("P1", "P2", "P3"))
                where = f"{trip} case {case} {day} {hr:02d}:00"
                if None in (p1, p2, p3):
                    problems.append(f"{where}: a run is missing")
                    continue
                for r in (p1, p2, p3):
                    if "planned_h" in r and r.get("replayed_h") is None:
                        problems.append(f"{where} {r['planner']}: plan not replayed")
                    if r["verdict"].startswith("STRANDED"):
                        problems.append(f"{where} {r['planner']}: stranded")
                if "planned_h" not in p1 and ("planned_h" in p2 or "planned_h" in p3):
                    problems.append(f"{where} P1: no plan although a heat-aware planner has one")
                for r in (p2, p3):
                    if "planned_h" in r and (r["verdict"] != "safe"
                                             or r["replayed_h"] != r["planned_h"]):
                        problems.append(f"{where} {r['planner']}: plan made with the real heat "
                                        f"does not replay as planned ({r['verdict']}, "
                                        f"{r['planned_h']} h vs {r['replayed_h']} h)")
                if "planned_h" in p2 and ("planned_h" not in p3
                                          or p3["planned_h"] > p2["planned_h"]):
                    problems.append(f"{where}: P3 is worse than P2")
    return problems


def same_as_committed(rows, path):
    """Compare with the committed CSV, ignoring the seconds column."""
    if not path.exists():
        return None
    with path.open(newline="", encoding="utf-8") as f:
        old = list(csv.DictReader(f))
    if old and "trip" not in old[0]:          # results from before T17 (one trip)
        return None
    keep = [c for c in scenarios.COLS if c != "seconds"]
    norm = lambda r: tuple("" if r.get(c) is None else str(r.get(c)) for c in keep)
    return [norm(r) for r in old] == [norm(r) for r in rows]


def main():
    s = time.time()
    say("T14 gate, battery step 0.1 %, start at 90 %\n")
    say("1. P1, P2, P3 x trips x 24 departure hours x 2 days x 2 charger cases, every plan replayed")
    try:
        rows = scenarios.run(0.1, jobs=2)
        err = None
    except Exception as e:          # the gate reports errors instead of hiding them
        rows, err = [], repr(e)
    if err:
        say(f"   ERROR while running: {err}")
    n_plans = sum("planned_h" in r for r in rows)
    say(f"   {len(rows)} runs finished ({sum(r['case'] == 'A' for r in rows)} in case A), "
        f"{n_plans} plans, all replayed")
    problems = check_runs(rows) if rows else ["no runs"]

    say("\n2. Checks on every run")
    if problems:
        for p in problems:
            say(f"   PROBLEM: {p}")
    else:
        say("   no errors; nobody strands; P1 has a plan wherever any planner does; P2 and P3 plans replay safely in exactly")
        say("   the planned time; P3 has a plan whenever P2 does and is never slower")
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        scenarios.summary(rows)
    for line in buf.getvalue().splitlines():
        say("   " + line if line else "")

    say("\n3. Reproducible")
    same = same_as_committed(rows, RESULTS / "scenarios_0.1.csv")
    say("   same as the committed experiments/results/scenarios_0.1.csv (all columns but seconds)"
        if same else f"   DIFFERENT from the committed scenarios_0.1.csv: {same}")
    if same is False:
        problems.append("rerun differs from the committed scenarios_0.1.csv")

    say("\n4. A* = UCS on real trips (P3, waiting allowed)")
    planner.set_battery_steps(10)
    graphs = {}
    for trip, case, _, _ in SPOT:
        if (trip, case) in graphs:
            continue
        g, info = load_graph(trip)
        if case == "B":
            drop_tesla_planned(g, info)
        graphs[(trip, case)] = (g, info, make_h2(g, info["destination"]))
    for trip, case, day, hr in SPOT:
        g, info, h = graphs[(trip, case)]
        clim = climate(info, day)
        O, D = info["origin"], info["destination"]
        a = search(g, O, D, B0, hr * 60, clim, h, check_consistency=True)
        t1 = time.time()
        u = search(g, O, D, B0, hr * 60, clim, ZERO_H)
        ok = a["cost"] == u["cost"] and a["violations"] == 0
        waits = sum(w for k, w in a["plan"] if k == "wait") if a["plan"] else 0
        say(f"   {trip:<15} case {case} {day:6s} {hr:02d}:00  A* {a['cost']} min ({a['expansions']:,} states)  "
            f"UCS {u['cost']} min ({u['expansions']:,} states, {time.time() - t1:.0f} s)  "
            f"waits {waits} min  {'ok' if ok else 'MISMATCH'}")
        if not ok:
            problems.append(f"A* != UCS: {trip} case {case} {day} {hr}")

    say(f"\nGATE {'PASSED' if not problems and not err else 'FAILED'} ({time.time() - s:.0f} s)")
    (RESULTS / "gate.txt").write_text("\n".join(out) + "\n", encoding="utf-8")
    return 0 if not problems and not err else 1


if __name__ == "__main__":
    sys.exit(main())
