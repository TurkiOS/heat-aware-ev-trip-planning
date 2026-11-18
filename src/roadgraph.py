"""
Load the Riyadh-Jeddah road graph built by data/roads/build_graph.py (T09)
into the planner's Graph.

    from roadgraph import load_graph
    g, info = load_graph()                      # all chargers (open + coming soon)
    g, info = load_graph(statuses={"open"})     # open chargers only

data/processed/ holds:
    nodes.csv   node_id, lat, lon, kind      kind: origin, destination,
                                                   charger, junction, waypoint
    edges.csv   u, v, km, minutes, mid_lat, mid_lon, highway, name
                (each road once; the Graph gets both directions)
    chargers_on_graph.csv   T10's chargers with the node each is attached to

info has: origin, destination, coords (node -> (lat, lon)),
edge_mid ((u, v) -> (lat, lon), both directions) and chargers_at
(node -> list of charger rows), for temperatures (T08) and figures.

    climate(info, "summer")   # T11: a Climate for the planner, with each road
                              # piece at the ERA5 cell of its midpoint and each
                              # place at the cell of its own position

Only the Python 3 standard library is used.
"""
import csv
from pathlib import Path

from planner import Climate, Graph

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"


def load_graph(statuses=("open", "coming soon"), folder=PROCESSED):
    g = Graph()
    coords, origin, dest = {}, None, None
    with open(folder / "nodes.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            coords[r["node_id"]] = (float(r["lat"]), float(r["lon"]))
            if r["kind"] == "origin":
                origin = r["node_id"]
            elif r["kind"] == "destination":
                dest = r["node_id"]
    edge_mid = {}
    with open(folder / "edges.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            u, v = r["u"], r["v"]
            km, mins = float(r["km"]), int(r["minutes"])
            g.edges.setdefault(u, []).append((v, km, mins))
            g.edges.setdefault(v, []).append((u, km, mins))
            mid = (float(r["mid_lat"]), float(r["mid_lon"]))
            edge_mid[(u, v)] = edge_mid[(v, u)] = mid
    chargers_at = {}
    with open(folder / "chargers_on_graph.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] in statuses:
                chargers_at.setdefault(r["node_id"], []).append(r)
    g.chargers = set(chargers_at)
    g.wait_places = g.chargers | {origin}
    info = {"origin": origin, "destination": dest, "coords": coords,
            "edge_mid": edge_mid, "chargers_at": chargers_at}
    return g, info


def climate(info, which="summer"):
    """The planner's Climate for one ERA5 day (T08): each road piece uses the
    cell at its midpoint (as in temps_<season>.csv), each place the cell at
    its own position. which: "summer", "winter", a date, or a loaded
    Temperatures."""
    from temperature import Temperatures
    temps = which if isinstance(which, Temperatures) else Temperatures.load(which)
    edge_tfun = {uv: temps.cell(*mid) for uv, mid in info["edge_mid"].items()}
    node_tfun = {n: temps.cell(*c) for n, c in info["coords"].items()}
    return Climate(edge_tfun, node_tfun, label=temps.date)
