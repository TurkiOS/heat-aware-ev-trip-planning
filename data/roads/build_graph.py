"""
Riyadh-Jeddah road graph from OpenStreetMap (task T09).

    python data/roads/build_graph.py download [--refresh]
        Download motorway and trunk roads (and their links) within 25 km of
        the OSRM Riyadh-Jeddah route (T10's data/chargers/raw/route_osrm.json)
        with osmnx, as one Overpass query, into raw/corridor.graphml.

    python data/roads/build_graph.py build
        Turn the OSM graph into the planner's graph and write data/processed/:
          nodes.csv, edges.csv          (read by src/roadgraph.py)
          chargers_on_graph.csv         (T10's chargers on their graph node)
          temps_summer.csv, temps_winter.csv   T(segment, hour) from T08,
                                        if T08's tables exist

How the OSM graph is simplified:
  1. Keep the largest strongly connected part; drive times from speed limits
     (OSM maxspeed, else SPEEDS by road type).
  2. Key places: the origin (Riyadh centre), the destination (Jeddah centre)
     and the chargers in data/chargers/chargers.csv. Chargers are grouped
     into one key place when their OSM nodes are within CLUSTER_KM, so a
     city's many chargers do not become many short roads (each road's time
     is rounded up to 15 minutes in the planner).
  3. From each key place, a Dijkstra search (by drive time) that does not
     pass through other key places finds its neighbouring key places; each
     such fastest road becomes one road of the planner's graph (the faster
     direction when the two differ, e.g. on divided highways).
  4. Each road is cut at OSM nodes into pieces of at most SEG_MIN = 15
     minutes ("waypoints"). The planner rounds every piece up to a 15-minute
     slot, so pieces just under 15 minutes lose little time; and each piece
     gets its own temperature (T08) at its midpoint. Roads meet at key
     places, which is where the planner's choices (charge, wait) are; a
     stretch shared by two roads is kept once.

Needs: osmnx, networkx, shapely (see requirements.txt).
Road data (c) OpenStreetMap contributors, ODbL.
"""
import argparse
import csv
import heapq
import json
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = HERE / "raw"
GRAPHML = RAW / "corridor.graphml"
ROUTE = ROOT / "data" / "chargers" / "raw" / "route_osrm.json"
CHARGERS = ROOT / "data" / "chargers" / "chargers.csv"
OUT = ROOT / "data" / "processed"

ORIGIN = (24.7136, 46.6753)       # Riyadh centre (same as T10)
DEST = (21.4858, 39.1925)         # Jeddah centre
BUFFER_DEG = 0.25                 # ~25 km around the route (same as T10)
ATTACH_KM = 5.0                   # a charger farther than this from a road is left out
CLUSTER_KM = 5.0                  # chargers this close share one key place
SEG_MIN = 15.0                    # road pieces at most this long (the planner's slot)
SPEEDS = {"motorway": 120, "trunk": 100, "motorway_link": 60, "trunk_link": 50}
OVERPASS = "https://overpass.kumi.systems/api"
FILTER = '["highway"~"^(motorway|trunk)(_link)?$"]'


def haversine_km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (*a, *b))
    h = (math.sin((la2 - la1) / 2) ** 2
         + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(math.sqrt(h))


# ------------------------------------------------------------------ download
def download(refresh):
    import osmnx as ox
    from shapely.geometry import LineString
    if GRAPHML.exists() and not refresh:
        print(f"have {GRAPHML.relative_to(ROOT)}")
        return
    coords = json.loads(ROUTE.read_text())["data"]["coordinates"]
    poly = LineString(coords).simplify(0.01).buffer(BUFFER_DEG)
    ox.settings.cache_folder = str(RAW / "cache")
    ox.settings.requests_timeout = 900
    ox.settings.max_query_area_size = 1e13      # one query instead of ~30
    ox.settings.overpass_url = OVERPASS
    # simplify=False keeps a node every few hundred metres, so a charger's
    # nearest node is about its nearest point on the road
    G = ox.graph_from_polygon(poly, custom_filter=FILTER, simplify=False,
                              retain_all=False, truncate_by_edge=True)
    RAW.mkdir(exist_ok=True)
    ox.save_graphml(G, GRAPHML)
    print(f"saved {GRAPHML.relative_to(ROOT)}: {len(G)} nodes, {G.number_of_edges()} edges")


# --------------------------------------------------------------------- build
def load_osm():
    import osmnx as ox
    G = ox.load_graphml(GRAPHML)
    G = ox.truncate.largest_component(G, strongly=True)
    G = ox.add_edge_speeds(G, hwy_speeds=SPEEDS, fallback=80)
    G = ox.add_edge_travel_times(G)
    pos = {n: (d["y"], d["x"]) for n, d in G.nodes(data=True)}
    adj = {n: [] for n in G}
    for u, v, d in G.edges(data=True):
        hwy = d.get("highway")
        hwy = hwy[0] if isinstance(hwy, list) else hwy
        name = d.get("ref") or d.get("name") or ""
        name = name[0] if isinstance(name, list) else name
        adj[u].append((v, d["length"] / 1000.0, d["travel_time"] / 60.0, hwy, str(name)))
    # keep only the fastest of parallel edges
    for u in adj:
        best = {}
        for e in adj[u]:
            if e[0] not in best or e[2] < best[e[0]][2]:
                best[e[0]] = e
        adj[u] = list(best.values())
    return pos, adj


def nearest(pos, point):
    return min(pos, key=lambda n: haversine_km(pos[n], point))


def key_places(pos):
    """origin, destination and charger clusters -> {osm node: kind}."""
    with open(CHARGERS, encoding="utf-8", newline="") as f:
        chargers = list(csv.DictReader(f))
    # snap each charger to its nearest OSM node (a coarse grid first, for speed)
    cell = {}
    for n, (la, lo) in pos.items():
        cell.setdefault((round(la, 1), round(lo, 1)), []).append(n)

    def snap(p):
        la, lo = round(p[0], 1), round(p[1], 1)
        cands = [n for dla in (-0.1, 0, 0.1) for dlo in (-0.1, 0, 0.1)
                 for n in cell.get((round(la + dla, 1), round(lo + dlo, 1)), [])]
        if not cands:
            return None, math.inf
        n = min(cands, key=lambda n: haversine_km(pos[n], p))
        return n, haversine_km(pos[n], p)

    snapped, far = [], []
    for c in chargers:
        n, km = snap((float(c["lat"]), float(c["lon"])))
        (snapped if km <= ATTACH_KM else far).append((c, n, km))
    # greedy clustering: chargers in order along the route, a new key place
    # whenever a charger's node is farther than CLUSTER_KM from all existing ones
    places = []
    for c, n, km in snapped:
        for p in places:
            if haversine_km(pos[p], pos[n]) <= CLUSTER_KM:
                break
        else:
            places.append(n)
    origin, dest = nearest(pos, ORIGIN), nearest(pos, DEST)
    kinds = {p: "charger" for p in places}
    kinds[origin], kinds[dest] = "origin", "destination"
    return kinds, snapped, far


def neighbours(adj, src, keys):
    """Shortest roads (by time) from src to key places, not through others."""
    dist, prev = {src: 0.0}, {src: None}
    pq = [(0.0, src)]
    found = {}
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        if u != src and u in keys:
            found[u] = d
            continue                      # do not pass through a key place
        for v, km, mins, hwy, name in adj[u]:
            nd = d + mins
            if nd < dist.get(v, math.inf):
                dist[v], prev[v] = nd, u
                heapq.heappush(pq, (nd, v))
    paths = {}
    for k in found:
        path, x = [], k
        while x is not None:
            path.append(x)
            x = prev[x]
        paths[k] = path[::-1]
    return paths


def build():
    pos, adj = load_osm()
    kinds, snapped, far = key_places(pos)
    keys = set(kinds)
    print(f"OSM: {len(pos):,} nodes; key places: {len(keys)} "
          f"({sum(k == 'charger' for k in kinds.values())} charger places)")
    edge_of = {(u, e[0]): e for u in adj for e in adj[u]}

    # 1. key-to-key roads as OSM node paths (one per unordered pair, the faster)
    roads = {}
    for k in keys:
        for j, path in neighbours(adj, k, keys).items():
            mins = sum(edge_of[(a, b)][2] for a, b in zip(path, path[1:]))
            pair = frozenset((k, j))
            if pair not in roads or mins < roads[pair][0]:
                roads[pair] = (mins, path)
    # 2. cut each road into pieces of at most SEG_MIN minutes, at OSM nodes
    #    ("waypoints"). Roads meet at key places, and where two roads share a
    #    stretch they also share its waypoints.
    nodes, edges = dict(kinds), []
    for ri, (_, path) in enumerate(sorted(roads.values(), key=lambda r: r[1][0])):
        es_all = [edge_of[(x, y)] for x, y in zip(path, path[1:])]
        cuts, t = [0], 0.0                            # indexes into path
        for i, e in enumerate(es_all):
            if t + e[2] > SEG_MIN and i > cuts[-1]:
                cuts.append(i)
                t = 0.0
            t += e[2]
        cuts.append(len(path) - 1)
        for i0, i1 in zip(cuts, cuts[1:]):
            u, v, es = path[i0], path[i1], es_all[i0:i1]
            for n in (u, v):
                nodes.setdefault(n, "waypoint")
            main = max(es, key=lambda x: x[1])
            edges.append({"u": u, "v": v, "km": sum(x[1] for x in es),
                          "min": sum(x[2] for x in es), "mid": pos[path[(i0 + i1) // 2]],
                          "highway": main[3], "name": main[4], "road": ri})
    # roads leaving the same place share their first stretch, so the same
    # piece can come from several roads: keep each piece once (the faster)
    best = {}
    for e in edges:
        pair = frozenset((e["u"], e["v"]))
        if pair not in best or e["min"] < best[pair]["min"]:
            best[pair] = e
    edges = list(best.values())
    nid = {n: (k if k in ("origin", "destination") else
                f"c{n}" if k == "charger" else f"w{n}") for n, k in nodes.items()}
    OUT.mkdir(exist_ok=True)
    with open(OUT / "nodes.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["node_id", "lat", "lon", "kind"])
        for n, k in sorted(nodes.items(), key=lambda x: -pos[x[0]][1]):    # east to west
            w.writerow([nid[n], f"{pos[n][0]:.6f}", f"{pos[n][1]:.6f}", k])
    with open(OUT / "edges.csv", "w", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["u", "v", "km", "minutes", "mid_lat", "mid_lon", "highway", "name"])
        for e in edges:
            w.writerow([nid[e["u"]], nid[e["v"]], f"{e['km']:.2f}", max(1, round(e["min"])),
                        f"{e['mid'][0]:.6f}", f"{e['mid'][1]:.6f}", e["highway"], e["name"]])
    # 4. chargers on their key place
    places = [n for n, k in kinds.items() if k == "charger"]
    rows = []
    for c, n, km in snapped:
        p = min(places, key=lambda p: haversine_km(pos[p], pos[n]))
        rows.append({**c, "node_id": nid[p],
                     "node_km": f"{haversine_km(pos[p], (float(c['lat']), float(c['lon']))):.2f}"})
    with open(OUT / "chargers_on_graph.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"graph: {len(nodes)} nodes, {len(edges)} roads; "
          f"{len(rows)} of {len(rows) + len(far)} chargers attached")
    for c, n, km in far:
        print(f"  not attached ({km:.0f} km from a motorway/trunk road): {c['id']} {c['name'][:50]}")
    write_temps(edges, nid)


def write_temps(edges, nid):
    """T(segment, hour) for both T08 days, segment = 'u|v'."""
    sys.path.insert(0, str(ROOT / "src"))
    from temperature import Temperatures
    for season in ("summer", "winter"):
        try:
            temps = Temperatures.load(season)
        except FileNotFoundError:
            print(f"  no T08 table for {season}; skipped temps_{season}.csv")
            continue
        segs = [(f"{nid[e['u']]}|{nid[e['v']]}", *e["mid"]) for e in edges]
        with open(OUT / f"temps_{season}.csv", "w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(["segment", "local_hour", "t_c"])
            for seg, h, t in temps.segment_table(segs):
                w.writerow([seg, h, f"{t:.1f}"])
        print(f"  wrote temps_{season}.csv ({temps.date})")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["download", "build"])
    ap.add_argument("--refresh", action="store_true")
    a = ap.parse_args()
    download(a.refresh) if a.cmd == "download" else build()
