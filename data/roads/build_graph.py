"""
Saudi intercity road graph from OpenStreetMap (task T09; widened to the
6 cities and 6 trips of data/trips.csv in T17-T18).

    python data/roads/build_graph.py download [--refresh]
        Download motorway and trunk roads (and their links) within 25 km of
        the OSRM route of every trip (data/chargers/raw/routes_osrm.json,
        written by data/chargers/chargers.py fetch) with osmnx, into
        raw/network.graphml.

    python data/roads/build_graph.py build
        Turn the OSM graph into the planner's graph and write data/processed/:
          nodes.csv, edges.csv          (read by src/roadgraph.py)
          chargers_on_graph.csv         (T10's chargers on their graph node)
          temps_summer.csv, temps_winter.csv   T(segment, hour) from T08,
                                        if T08's tables exist

How the OSM graph is simplified:
  1. Keep the largest strongly connected part; drive times from speed limits
     (OSM maxspeed, else SPEEDS by road type).
  2. Key places: the 10 city centres of data/cities.csv (node_id = city
     name, kind "city") and the chargers in data/chargers/chargers.csv. Chargers are grouped
     into one key place when their OSM nodes are within CLUSTER_KM, so a
     city's many chargers do not become many short roads (each road's time
     is rounded up to 15 minutes in the planner). A charger place holds
     every OSM node within MEMBER_KM of its chargers' nodes, so it is on both
     carriageways of a divided highway (T17; a station serves both
     directions by U-turn).
  3. From each key place (from any of its OSM nodes), a Dijkstra search (by
     drive time) that does not pass through other key places finds its
     neighbouring key places; each such fastest road becomes one road of the
     planner's graph (the faster direction when the two differ, e.g. on
     divided highways).
  4. Each road is cut at OSM nodes into pieces of at most SEG_MIN = 15
     minutes ("waypoints"). The planner rounds every piece up to a 15-minute
     slot, so pieces just under 15 minutes lose little time; and each piece
     gets its own temperature (T08) at its midpoint. Roads meet at key
     places, which is where the planner's choices (charge, wait) are; a
     stretch shared by two roads is kept once.
  5. Each piece lists the trips whose corridor (BUFFER_DEG around the trip's
     OSRM route) holds any of its OSM nodes (edges.csv column trips); a trip
     is planned on its own corridor only (src/roadgraph.py), as T09 did.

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
GRAPHML = RAW / "network.graphml"
ROUTES = ROOT / "data" / "chargers" / "raw" / "routes_osrm.json"   # all trips (T17)
CITIES = ROOT / "data" / "cities.csv"
CHARGERS = ROOT / "data" / "chargers" / "chargers.csv"
OUT = ROOT / "data" / "processed"

BUFFER_DEG = 0.25                 # ~25 km around the route (same as T10)
ATTACH_KM = 5.0                   # a charger farther than this from a road is left out
CLUSTER_KM = 5.0                  # chargers this close share one key place
MEMBER_KM = 0.3                   # OSM nodes this close to a charger belong to its place
                                  # (both carriageways of a divided highway, T17)
SEG_MIN = 15.0                    # road pieces at most this long (the planner's slot)
EDGE_MARGIN_DEG = 0.5             # road pieces this far outside the ERA5 table use its edge
                                  # cell (none since T18; T17 needed it for Hail-Tabuk)
SPEEDS = {"motorway": 120, "trunk": 100, "motorway_link": 60, "trunk_link": 50}
OVERPASS = "https://overpass-api.de/api"   # kumi.systems hung in T17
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
    from shapely.ops import unary_union
    routes = json.loads(ROUTES.read_text(encoding="utf-8"))["data"]
    poly = unary_union([LineString(r["coordinates"]).simplify(0.01).buffer(BUFFER_DEG)
                        for r in routes.values()])
    ox.settings.cache_folder = str(RAW / "cache")
    ox.settings.requests_timeout = 900
    ox.settings.max_query_area_size = 5e10      # a few dozen queries over the network
    ox.settings.overpass_url = OVERPASS
    ox.settings.log_console = True               # progress per sub-query
    ox.settings.overpass_rate_limit = True
    # simplify=False keeps a node every few hundred metres, so a charger's
    # nearest node is about its nearest point on the road
    G = ox.graph_from_polygon(poly, custom_filter=FILTER, simplify=False,
                              retain_all=False, truncate_by_edge=True)
    RAW.mkdir(exist_ok=True)
    ox.save_graphml(G, GRAPHML)
    print(f"saved {GRAPHML.relative_to(ROOT)}: {len(G)} nodes, {G.number_of_edges()} edges")


# --------------------------------------------------------------------- build
def add_speeds(G, fallback=80.0):
    """speed_kph and travel_time (s) on every edge, as ox.add_edge_speeds(G,
    hwy_speeds=SPEEDS, fallback=80) and ox.add_edge_travel_times compute them
    for this graph (downloaded with simplify=False, so no lists): the OSM
    maxspeed, cleaned by osmnx's own parser, else SPEEDS by road type, else
    the mean tagged speed of that road type, else fallback. Done here because
    the osmnx functions go through geopandas/pyproj, whose DLL can be blocked
    by Windows application control (T18)."""
    from osmnx.routing import _clean_maxspeed
    clean = {}
    for _, _, d in G.edges(data=True):
        hwy = d.get("highway")
        d["_hwy"] = hwy[0] if isinstance(hwy, list) else hwy
        d["_kph"] = _clean_maxspeed(str(d["maxspeed"])) if "maxspeed" in d else None
        clean.setdefault(d["_hwy"], []).append(d["_kph"])
    typ = {h: SPEEDS.get(h) for h in clean}
    for h, vals in clean.items():
        if typ[h] is None:
            seen = [v for v in vals if v is not None]
            typ[h] = sum(seen) / len(seen) if seen else fallback
    for _, _, d in G.edges(data=True):
        d["speed_kph"] = d["_kph"] if d["_kph"] is not None else typ[d["_hwy"]]
        d["travel_time"] = (d["length"] / 1000) / (d["speed_kph"] / (60 * 60))
        del d["_hwy"], d["_kph"]
    return G


def load_osm():
    import osmnx as ox
    G = ox.load_graphml(GRAPHML)
    G = ox.truncate.largest_component(G, strongly=True)
    G = add_speeds(G)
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
    """The cities (data/cities.csv) and charger clusters -> {osm node: kind},
    plus {osm node: city name} for the cities."""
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
    places, member = [], {}
    for c, n, km in snapped:
        for p in places:
            if haversine_km(pos[p], pos[n]) <= CLUSTER_KM:
                break
        else:
            places.append(n)
            p = n
        member[n] = p
    # a place is reachable from every road within MEMBER_KM of its chargers'
    # nodes: on a divided highway both carriageways (T17; a station serves
    # both directions by U-turn, and T09's graph only reached Zalim by luck)
    for n, p in list(member.items()):
        la, lo = round(pos[n][0], 1), round(pos[n][1], 1)
        for dla in (-0.1, 0, 0.1):
            for dlo in (-0.1, 0, 0.1):
                for m in cell.get((round(la + dla, 1), round(lo + dlo, 1)), []):
                    if m not in member and haversine_km(pos[m], pos[n]) <= MEMBER_KM:
                        member[m] = p
    kinds = {p: "charger" for p in places}
    city_of = {}
    with open(CITIES, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            centre = (float(r["lat"]), float(r["lon"]))
            n = nearest(pos, centre)
            kinds[n], city_of[n] = "city", r["city"]
            print(f"  {r['city']}: nearest motorway/trunk node {haversine_km(pos[n], centre):.1f} km from the centre")
            member[n] = n
    return kinds, snapped, far, city_of, member


def neighbours(adj, src, member):
    """Shortest roads (by time) from key place src (from any of its OSM
    nodes) to other key places (to any of theirs), not through others.
    member: OSM node -> its key place. Returns {key place: OSM node path}."""
    starts = [n for n, k in member.items() if k == src]
    dist, prev = {n: 0.0 for n in starts}, {n: None for n in starts}
    pq = [(0.0, n) for n in starts]
    found = {}
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        k = member.get(u)
        if k is not None and k != src:
            if k not in found or d < found[k][0]:
                found[k] = (d, u)
            continue                      # do not pass through a key place
        for v, km, mins, hwy, name in adj[u]:
            nd = d + mins
            if nd < dist.get(v, math.inf):
                dist[v], prev[v] = nd, u
                heapq.heappush(pq, (nd, v))
    paths = {}
    for k, (_, end) in found.items():
        path, x = [], end
        while x is not None:
            path.append(x)
            x = prev[x]
        paths[k] = path[::-1]
    return paths


def build():
    pos, adj = load_osm()
    kinds, snapped, far, city_of, member = key_places(pos)
    keys = set(kinds)
    member = {n: k for n, k in member.items() if k in keys}   # a city may replace a place
    print(f"OSM: {len(pos):,} nodes; key places: {len(keys)} "
          f"({sum(k == 'charger' for k in kinds.values())} charger places, "
          f"{len(member)} OSM nodes in them)")
    edge_of = {(u, e[0]): e for u in adj for e in adj[u]}
    rep = lambda n: member.get(n, n)            # an OSM node -> its key place (or itself)

    # 1. key-to-key roads as OSM node paths (one per unordered pair, the faster)
    roads = {}
    for k in keys:
        for j, path in neighbours(adj, k, member).items():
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
            u, v, es = rep(path[i0]), rep(path[i1]), es_all[i0:i1]
            for n in (u, v):
                nodes.setdefault(n, "waypoint")
            main = max(es, key=lambda x: x[1])
            edges.append({"u": u, "v": v, "km": sum(x[1] for x in es),
                          "min": sum(x[2] for x in es), "mid": pos[path[(i0 + i1) // 2]],
                          "highway": main[3], "name": main[4], "road": ri,
                          "osm": path[i0:i1 + 1]})
    # roads leaving the same place share their first stretch, so the same
    # piece can come from several roads: keep each piece once (the faster)
    best = {}
    for e in edges:
        pair = frozenset((e["u"], e["v"]))
        if pair not in best or e["min"] < best[pair]["min"]:
            best[pair] = e
    edges = list(best.values())
    nid = {n: (city_of[n] if k == "city" else
                f"c{n}" if k == "charger" else f"w{n}") for n, k in nodes.items()}
    # 3. each piece's trips: those whose corridor (BUFFER_DEG around the
    #    trip's OSRM route, as downloaded) holds any of its OSM nodes, i.e.
    #    the roads T09's download would have had for that trip alone. The
    #    planner plans a trip on its own corridor only (T17), as T09 did for
    #    Riyadh-Jeddah: on the whole network P3's search explores roads to
    #    every other city and becomes far too slow.
    inside = corridors(pos, {n for e in edges for n in e["osm"]})
    for e in edges:
        e["trips"] = ";".join(t for t in inside if any(n in inside[t] for n in e["osm"]))
    # pieces in no trip's corridor are never used (T18: the download also has
    # the roads of trips dropped since): keep only the corridors' pieces
    n_all = len(edges)
    edges = [e for e in edges if e["trips"]]
    used = {n for e in edges for n in (e["u"], e["v"])}
    nodes = {n: k for n, k in nodes.items() if n in used}
    print(f"kept {len(edges)} of {n_all} road pieces (in a trip's corridor)")
    OUT.mkdir(exist_ok=True)
    with open(OUT / "nodes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["node_id", "lat", "lon", "kind"])
        for n, k in sorted(nodes.items(), key=lambda x: -pos[x[0]][1]):    # east to west
            w.writerow([nid[n], f"{pos[n][0]:.6f}", f"{pos[n][1]:.6f}", k])
    with open(OUT / "edges.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["u", "v", "km", "minutes", "mid_lat", "mid_lon", "highway", "name", "trips"])
        for e in edges:
            w.writerow([nid[e["u"]], nid[e["v"]], f"{e['km']:.2f}", max(1, round(e["min"])),
                        f"{e['mid'][0]:.6f}", f"{e['mid'][1]:.6f}", e["highway"], e["name"],
                        e["trips"]])
    # 4. chargers on their key place
    places = [n for n, k in kinds.items() if k == "charger"]
    rows, off = [], []
    for c, n, km in snapped:
        p = min(places, key=lambda p: haversine_km(pos[p], pos[n]))
        if p not in used:
            off.append(c)
            continue
        rows.append({**c, "node_id": nid[p],
                     "node_km": f"{haversine_km(pos[p], (float(c['lat']), float(c['lon']))):.2f}"})
    with open(OUT / "chargers_on_graph.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(f"graph: {len(nodes)} nodes, {len(edges)} roads; "
          f"{len(rows)} of {len(rows) + len(off) + len(far)} chargers attached")
    for c in off:
        print(f"  not attached (its place is in no trip's corridor): {c['id']} {c['name'][:50]}")
    for c, n, km in far:
        print(f"  not attached ({km:.0f} km from a motorway/trunk road): {c['id']} {c['name'][:50]}")
    write_temps(edges, nid)


def corridors(pos, nodes):
    """{trip: set of graph nodes within BUFFER_DEG of the trip's OSRM route}."""
    from shapely.geometry import LineString, Point
    from shapely.prepared import prep
    routes = json.loads(ROUTES.read_text(encoding="utf-8"))["data"]
    out = {}
    for trip, r in routes.items():
        area = prep(LineString(r["coordinates"]).simplify(0.01).buffer(BUFFER_DEG))
        out[trip] = {n for n in nodes if area.contains(Point(pos[n][1], pos[n][0]))}
    return out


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
        outside = [s for s in segs if not temps.covers(s[1], s[2], margin=EDGE_MARGIN_DEG)]
        near = [s for s in segs if not temps.covers(s[1], s[2]) and s not in outside]
        if near:
            print(f"  {season}: {len(near)} road pieces lie up to {EDGE_MARGIN_DEG} deg outside "
                  f"the ERA5 table (up to {max(s[1] for s in near):.2f} N); they use the nearest "
                  "edge cell")
        if outside:
            print(f"  T08 table for {season} does not cover {len(outside)} road pieces "
                  f"(e.g. {outside[0][1]:.2f} N, {outside[0][2]:.2f} E); skipped temps_{season}.csv. "
                  "Run data/temperature/era5.py download and build for the wider area first.")
            continue
        with open(OUT / f"temps_{season}.csv", "w", newline="", encoding="utf-8") as f:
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
