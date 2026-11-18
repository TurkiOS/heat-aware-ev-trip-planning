"""
T11: the three planners on the real Riyadh-Jeddah corridor.

    python experiments/real_trip.py                 # summer, leave 14:00
    python experiments/real_trip.py --hour 8
    python experiments/real_trip.py --day winter
    python experiments/real_trip.py --all-hours     # one line per departure hour

Graph and chargers from T09/T10 (open + coming soon: with open chargers only
there is no plan at all), ERA5 temperatures from T08, with each road piece at
its own ERA5 cell and each charger at its own cell (planner.Climate).

P1: assumes 25 C everywhere, no waiting, keeps only the earliest arrival per place
P2: real heat, no waiting, keeps only the earliest arrival per place
P3: real heat, may wait at chargers and at the start (ours, A* with h2)

Every plan is then replayed in the simulator under the real temperatures.
Steps are the tested ones: 15-min slots, 1 % battery, charge targets
50..100 %, waits 15/60/120 min, waiting only at chargers and the start.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
from planner import (FLAT_25, RESERVE, charge_time, drive_cost, edge_T,  # noqa: E402
                     make_h2, node_T, search, simulate, up)
from roadgraph import climate, load_graph  # noqa: E402

B0 = 90                       # start at 90 %, as in T09 and T13


def clock(t):
    day, m = divmod(int(t), 24 * 60)
    return f"{m // 60:02d}:{m % 60:02d}" + (f" +{day}d" if day else "")


def plan_all(g, info, clim, t0, h):
    O, D = info["origin"], info["destination"]
    runs = {
        "P1": dict(Tfun=FLAT_25, allow_wait=False, dominance="fifo"),
        "P2": dict(Tfun=clim, allow_wait=False, dominance="fifo"),
        "P3": dict(Tfun=clim),
    }
    out = {}
    for name, kw in runs.items():
        s = time.time()
        p = search(g, O, D, B0, t0, h=h, **kw)
        p["seconds"] = time.time() - s
        p["replay"] = simulate(g, p["plan"], O, B0, t0, clim) if p["plan"] else None
        out[name] = p
    return out


def verdict(p):
    if p["plan"] is None:
        return "no plan"
    r = p["replay"]
    if not r["ok"]:
        return f"STRANDED at {r['stranded_at']}"
    if not r["safe"]:
        return f"unsafe (lowest {r['lowest']} %)"
    return "safe"


def itinerary(g, info, plan, t0, clim):
    """Charging and waiting stops of a plan, replayed under the real heat."""
    node, b, t = info["origin"], B0, t0
    rows, driven_km = [], 0.0
    for kind, arg in plan:
        if kind == "drive":
            km, mins = next((k, m) for v, k, m in g.edges[node] if v == arg)
            b -= drive_cost(km, mins, t, edge_T(clim, node, arg))
            t += up(mins)
            driven_km += km
            node = arg
        else:
            here = info["chargers_at"].get(node, [{"name": "start"}])[0]["name"]
            T = node_T(clim, node)(t)
            if kind == "charge":
                dt = up(charge_time(b, arg, t, node_T(clim, node)))
                rows.append(f"    {clock(t)}  km {driven_km:4.0f}  charge {b:3d} -> {arg:3d} %  "
                            f"{dt:3d} min  {T:4.1f} C  {here[:45]}")
                t += dt
                b = arg
            else:
                rows.append(f"    {clock(t)}  km {driven_km:4.0f}  wait   {arg:3d} min"
                            f"{'':12}{T:4.1f} C  {here[:45]}")
                t += arg
    rows.append(f"    {clock(t)}  km {driven_km:4.0f}  arrive with {b} %")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--day", default="summer")
    ap.add_argument("--hour", type=int, default=14)
    ap.add_argument("--all-hours", action="store_true")
    a = ap.parse_args()

    g, info = load_graph()
    clim = climate(info, a.day)
    h = make_h2(g, info["destination"])
    print(f"Riyadh -> Jeddah, ERA5 {clim.label} ({a.day}), start at {B0} %, "
          f"{len(g.chargers)} charger places (open + coming soon)\n")

    hours = range(24) if a.all_hours else [a.hour]
    if a.all_hours:
        cell = f"{'plan':>6} {'real':>6} {'replay':<12}"
        print(" dep |" + "|".join(f" {n}: {cell}" for n in ("P1", "P2", "P3"))
              + "| P3 waits | P3 s")
    for hour in hours:
        t0 = hour * 60
        res = plan_all(g, info, clim, t0, h)
        if a.all_hours:
            line = f" {hour:02d}  |"
            for name in ("P1", "P2", "P3"):
                p = res[name]
                if p["plan"] is None:
                    line += f" {name}: {'no plan':<26}|"
                    continue
                line += (f" {name}: {p['cost'] / 60:5.2f}h {p['replay']['time'] / 60:5.2f}h "
                         f"{verdict(p)[:12]:<12}|")
            p3 = res["P3"]
            w = sum(1 for k, _ in p3["plan"] if k == "wait") if p3["plan"] else 0
            print(line + f" {w:8d} | {p3['seconds']:.1f}")
            continue
        print(f"Leave Riyadh at {clock(t0)}\n")
        for name in ("P1", "P2", "P3"):
            p = res[name]
            print(f"  {name}: ", end="")
            if p["plan"] is None:
                print(f"no plan ({p['expansions']:,} states, {p['seconds']:.1f} s)\n")
                continue
            r = p["replay"]
            n_ch = sum(1 for k, _ in p["plan"] if k == "charge")
            n_w = sum(1 for k, _ in p["plan"] if k == "wait")
            print(f"planned {p['cost'] / 60:.2f} h, replayed {r['time'] / 60:.2f} h, "
                  f"lowest battery {r['lowest']} % -> {verdict(p)}; "
                  f"{n_ch} charges, {n_w} waits; {p['expansions']:,} states, {p['seconds']:.1f} s")
            if r["ok"]:
                print("\n".join(itinerary(g, info, p["plan"], t0, clim)))
            print()


if __name__ == "__main__":
    main()
