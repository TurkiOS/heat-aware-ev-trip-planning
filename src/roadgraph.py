"""
Load the road graph built by data/roads/build_graph.py (T09; all 6 trips
since T17, each planned on its own corridor)
into the planner's Graph.

    from roadgraph import load_graph, trips
    g, info = load_graph()                      # Riyadh -> Jeddah, all chargers
    g, info = load_graph("jeddah-dammam")       # any trip in data/trips.csv (T17)
    g, info = load_graph(statuses={"open"})     # open chargers only

data/processed/ holds:
    nodes.csv   node_id, lat, lon, kind      kind: city (node_id = city name),
                                                   charger, waypoint
    edges.csv   u, v, km, minutes, mid_lat, mid_lon, highway, name, trips
                (trips: the trips whose corridor holds the piece, ";"-separated)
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

DATA = Path(__file__).resolve().parent.parent / "data"
PROCESSED = DATA / "processed"


def trips():
    """The experiment's trips: {trip: (origin city, destination city)},
    in the order of data/trips.csv."""
    with open(DATA / "trips.csv", newline="", encoding="utf-8") as f:
        return {r["trip"]: (r["origin"], r["destination"]) for r in csv.DictReader(f)}


def load_graph(trip="riyadh-jeddah", statuses=("open", "coming soon"), folder=PROCESSED,
               corridor=True):
    """The planner's Graph for one trip. Waiting is allowed at the chargers
    and at the trip's origin.

    corridor=True (default): only the road pieces of the trip's corridor
    (edges.csv column trips: within 25 km of the trip's OSRM route, T17),
    and of those only the part connected to the origin, as T09's graph was
    for Riyadh-Jeddah. corridor=False: the whole network of all trips."""
    g = Graph()
    coords, cities, origin, dest = {}, [], None, None
    with open(folder / "nodes.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            coords[r["node_id"]] = (float(r["lat"]), float(r["lon"]))
            if r["kind"] == "city":
                cities.append(r["node_id"])
            elif r["kind"] == "origin":               # graphs built before T17
                origin = r["node_id"]
            elif r["kind"] == "destination":
                dest = r["node_id"]
    if cities:
        origin, dest = trips()[trip]
        assert origin in coords and dest in coords, (trip, origin, dest)
    edge_mid = {}
    with open(folder / "edges.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if corridor and "trips" in r and trip not in r["trips"].split(";"):
                continue
            u, v = r["u"], r["v"]
            km, mins = float(r["km"]), int(r["minutes"])
            g.edges.setdefault(u, []).append((v, km, mins))
            g.edges.setdefault(v, []).append((u, km, mins))
            mid = (float(r["mid_lat"]), float(r["mid_lon"]))
            edge_mid[(u, v)] = edge_mid[(v, u)] = mid
    if corridor:                     # the part of the corridor connected to the origin
        seen, stack = {origin}, [origin]
        while stack:
            for v, _, _ in g.edges.get(stack.pop(), []):
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        # If the destination is not connected (the corridor's motorways and
        # trunk roads do not join up, e.g. Riyadh-Abha before T18, whose direct road is
        # a primary road), no planner finds a plan; keep it as a lone place.
        connected = dest in seen
        g.edges = {u: es for u, es in g.edges.items() if u in seen}
        edge_mid = {uv: m for uv, m in edge_mid.items() if uv[0] in seen}
        coords = {n: c for n, c in coords.items() if n in seen or n == dest}
        cities = [c for c in cities if c in seen or c == dest]
    else:
        connected = True
    chargers_at = {}
    with open(folder / "chargers_on_graph.csv", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r["status"] in statuses and r["node_id"] in coords:
                chargers_at.setdefault(r["node_id"], []).append(r)
    g.chargers = set(chargers_at)
    g.wait_places = g.chargers | {origin}
    info = {"trip": trip, "origin": origin, "destination": dest, "cities": cities,
            "connected": connected,
            "coords": coords, "edge_mid": edge_mid, "chargers_at": chargers_at}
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
