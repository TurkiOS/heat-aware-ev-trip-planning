"""
DC fast chargers along the Riyadh-Jeddah corridor (task T10).

    python data/chargers/chargers.py fetch [--refresh]
        Collect candidate chargers near the corridor from three sources and
        write candidates.csv, the list to check by hand:
          - OpenStreetMap (Overpass API): amenity=charging_station
          - supercharge.info: Tesla Superchargers (open, planned, building)
          - EVIQ: the sites listed on eviq.sa/en/locations
        Downloads are kept in raw/ and reused, so the list can be rebuilt
        offline; --refresh downloads them again. Hand-check columns already
        filled in candidates.csv are kept when it is rewritten.

    python data/chargers/chargers.py final
        Write chargers.csv: the candidates checked by hand that are DC and
        either open (exists = yes) or coming soon (exists = soon), with name,
        lat, lon, power_kw, source, date_checked, status.

    python data/chargers/chargers.py attach NODES.csv [--max-km 5]
        Attach each charger in chargers.csv to its nearest node of T09's road
        graph and write chargers_on_graph.csv (adds node_id and node_km).
        NODES.csv needs the columns node_id, lat, lon. Chargers whose nearest
        node is farther than --max-km are listed and left out.

Chargers found by hand that no source lists (for example on PlugShare) are
added to candidates.csv as rows whose id starts with "manual"; fetch keeps them.

Only the Python 3 standard library is used.
"""
import csv
import datetime
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
RAW = HERE / "raw"
CANDIDATES = HERE / "candidates.csv"
FINAL = HERE / "chargers.csv"
ON_GRAPH = HERE / "chargers_on_graph.csv"
CHECKPOINTS = HERE / "checkpoints.csv"

DATA = HERE.parent
BUFFER_KM = 25                    # "near the corridor": within this of a trip's route
DUP_M = 150                       # flag two candidates closer than this
USER_AGENT = "heat-aware-ev-trip-planning (CS220 course project)"

OSRM = "https://router.project-osrm.org/route/v1/driving/"


def load_trips():
    """The experiment's trips (data/trips.csv) with their city coordinates
    (data/cities.csv): {trip: ((lat, lon), (lat, lon))}."""
    with (DATA / "cities.csv").open(encoding="utf-8", newline="") as f:
        cities = {r["city"]: (float(r["lat"]), float(r["lon"])) for r in csv.DictReader(f)}
    with (DATA / "trips.csv").open(encoding="utf-8", newline="") as f:
        return {r["trip"]: (cities[r["origin"]], cities[r["destination"]])
                for r in csv.DictReader(f)}, cities
OVERPASS = ["https://overpass-api.de/api/interpreter",
            "https://overpass.private.coffee/api/interpreter",
            "https://overpass.kumi.systems/api/interpreter"]
SUPERCHARGE = "https://supercharge.info/service/supercharge/allSites"
EVIQ = "https://www.eviq.sa/en/locations"

# Places used only to label each candidate; nearest within 35 km, else "highway".
PLACES = {"Riyadh": (24.7136, 46.6753), "Al Quwayiyah": (24.0737, 45.2806),
          "Taif": (21.2703, 40.4158), "Makkah": (21.4225, 39.8262),
          "Jeddah": (21.5433, 39.1728)}
PLACES.update({c: ll for c, ll in load_trips()[1].items() if c not in PLACES})

CHECK_COLS = ["exists", "dc", "power_kw", "date_checked", "checked_with", "notes"]
COLS = (["id", "name", "operator", "lat", "lon", "trip", "km_along_route", "km_from_route",
         "area", "source", "source_ref", "listed_status", "listed_power_kw",
         "maps_url", "source_url"] + CHECK_COLS)


# ------------------------------------------------------------- downloading
def http(url, data=None, timeout=180):
    req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8")


def cached(name, download, refresh):
    """Return the raw file's JSON, downloading it first if needed."""
    path = RAW / name
    if refresh or not path.exists():
        RAW.mkdir(exist_ok=True)
        data = download()
        data = {"fetched": datetime.date.today().isoformat(), "data": data}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"  downloaded {name}")
    return json.loads(path.read_text(encoding="utf-8"))


def get_routes():
    """OSRM route of every trip: {trip: {distance_m, coordinates [[lon, lat]]}}."""
    out = {}
    for trip, (a, b) in load_trips()[0].items():
        url = f"{OSRM}{a[1]},{a[0]};{b[1]},{b[0]}?overview=full&geometries=geojson&steps=false"
        r = json.loads(http(url))["routes"][0]
        out[trip] = {"distance_m": r["distance"], "coordinates": r["geometry"]["coordinates"]}
        time.sleep(1)                      # be gentle with the public demo server
    return out


def nearest_trip(lat, lon, routes):
    """(trip, km from its route, km along it) for the nearest trip route."""
    best = None
    for trip, coords in routes.items():
        d, along = project(lat, lon, coords)
        if best is None or d < best[1]:
            best = (trip, d, along)
    return best


def get_osm(bbox):
    s, w, n, e = bbox
    query = ('[out:json][timeout:120];'
             f'nwr["amenity"="charging_station"]({s},{w},{n},{e});out center tags;')
    body = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(5):               # public servers are often busy
        for url in OVERPASS:
            try:
                return json.loads(http(url, body))["elements"]
            except Exception as err:       # noqa: BLE001
                print(f"  overpass {url}: {err}")
        time.sleep(15 * 2 ** attempt)
    raise SystemExit("Overpass did not answer; try again later.")


def get_supercharge():
    sites = json.loads(http(SUPERCHARGE))
    return [s for s in sites if s.get("address", {}).get("country") == "Saudi Arabia"]


def get_eviq():
    """EVIQ's locations page embeds its sites as schema.org JSON-LD."""
    page = http(EVIQ)
    sites = []
    for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', page, re.S):
        items = json.loads(block)
        for x in items if isinstance(items, list) else [items]:
            if "geo" in x:
                sites.append({"name": x["name"], "city": x["address"].get("addressLocality"),
                              "street": x["address"].get("streetAddress"),
                              "lat": x["geo"]["latitude"], "lon": x["geo"]["longitude"],
                              "map": x.get("hasMap")})
    if not sites:
        raise SystemExit("No sites found on the EVIQ page; its layout may have changed.")
    return sites


# ---------------------------------------------------------------- geometry
def km_xy(lat, lon, lat0, lon0):
    """Local flat projection around (lat0, lon0), in km."""
    return ((lon - lon0) * 111.32 * math.cos(math.radians(lat0)), (lat - lat0) * 110.57)


def haversine_km(a, b):
    (la1, lo1), (la2, lo2) = [(math.radians(x), math.radians(y)) for x, y in (a, b)]
    h = (math.sin((la2 - la1) / 2) ** 2 +
         math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2)
    return 2 * 6371.0 * math.asin(math.sqrt(h))


def project(lat, lon, route):
    """(km from the route, km along the route to the nearest point)."""
    best, along, done = math.inf, 0.0, 0.0
    for (x1, y1), (x2, y2) in zip(route, route[1:]):
        ax, ay = km_xy(y1, x1, lat, lon)
        bx, by = km_xy(y2, x2, lat, lon)
        dx, dy = bx - ax, by - ay
        seg2 = dx * dx + dy * dy
        t = 0.0 if seg2 == 0 else max(0.0, min(1.0, -(ax * dx + ay * dy) / seg2))
        d = math.hypot(ax + t * dx, ay + t * dy)
        length = haversine_km((y1, x1), (y2, x2))
        if d < best:
            best, along = d, done + t * length
        done += length
    return best, along


def area(lat, lon):
    name, d = min(((p, haversine_km((lat, lon), c)) for p, c in PLACES.items()),
                  key=lambda x: x[1])
    return name if d <= 35 else "highway"


def maps_url(lat, lon):
    return f"https://www.google.com/maps/search/?api=1&query={lat:.6f},{lon:.6f}"


# --------------------------------------------------------------- candidates
def osm_power(tags):
    kw = []
    for k, v in tags.items():
        if k.startswith("socket:") and k.endswith(":output"):
            kw += [float(x) for x in re.findall(r"[\d.]+", v)]
    return max(kw) if kw else ""


def candidates(refresh):
    print("Sources:")
    routes_raw = cached("routes_osrm.json", get_routes, refresh)
    routes = {t: r["coordinates"] for t, r in routes_raw["data"].items()}
    lats = [p[1] for c in routes.values() for p in c]
    lons = [p[0] for c in routes.values() for p in c]
    pad = BUFFER_KM / 100.0
    bbox = (min(lats) - pad, min(lons) - pad, max(lats) + pad, max(lons) + pad)
    osm = cached("osm_charging_stations_network.json", lambda: get_osm(bbox), refresh)
    sc = cached("supercharge_saudi.json", get_supercharge, refresh)
    ev = cached("eviq_sites.json", get_eviq, refresh)
    print(f"  {len(routes)} trip routes, {sum(r['distance_m'] for r in routes_raw['data'].values()) / 1000:,.0f} km "
          f"(OSRM, fetched {routes_raw['fetched']})")

    rows = []
    # Tesla: supercharge.info, merged with its OSM node when it names one.
    tesla_osm = {}
    for s in sc["data"]:
        lat, lon = s["gps"]["latitude"], s["gps"]["longitude"]
        if s.get("osmId"):
            tesla_osm[str(s["osmId"])] = s["id"]
        ps = s.get("plugshareId")
        rows.append({"id": f"sc{s['id']}", "name": s["name"], "operator": "Tesla",
                     "lat": lat, "lon": lon, "source": "supercharge.info",
                     "source_ref": str(s["id"]), "listed_status": s["status"].lower(),
                     "listed_power_kw": s.get("powerKilowatt") or "",
                     "source_url": (f"https://www.plugshare.com/location/{ps}" if ps
                                    else "https://supercharge.info/map"),
                     "_osm": str(s.get("osmId") or "")})
    for e in osm["data"]:
        lat = e.get("lat", e.get("center", {}).get("lat"))
        lon = e.get("lon", e.get("center", {}).get("lon"))
        t = e.get("tags", {})
        if str(e["id"]) in tesla_osm:          # same site as a supercharge.info row
            for r in rows:
                if r.get("_osm") == str(e["id"]):
                    r["source"] = "supercharge.info+osm"
                    r["source_ref"] += f"; osm {e['type']}/{e['id']}"
            continue
        rows.append({"id": f"osm{e['type'][0]}{e['id']}",
                     "name": t.get("name") or t.get("name:en") or "",
                     "operator": t.get("operator") or t.get("brand") or "",
                     "lat": lat, "lon": lon, "source": "osm",
                     "source_ref": f"{e['type']}/{e['id']}", "listed_status": "",
                     "listed_power_kw": osm_power(t),
                     "source_url": f"https://www.openstreetmap.org/{e['type']}/{e['id']}"})
    for i, s in enumerate(ev["data"]):
        rows.append({"id": f"eviq{i + 1:02d}", "name": f"EVIQ {s['name']}",
                     "operator": "EVIQ", "lat": s["lat"], "lon": s["lon"],
                     "source": "eviq.sa", "source_ref": f"{s['street']}, {s['city']}",
                     "listed_status": "open", "listed_power_kw": "",
                     "source_url": s.get("map") or EVIQ})

    near = []
    for r in rows:
        r.pop("_osm", None)
        trip, d, along = nearest_trip(r["lat"], r["lon"], routes)
        if d > BUFFER_KM:
            continue
        r.update(trip=trip, km_from_route=round(d, 1), km_along_route=round(along),
                 area=area(r["lat"], r["lon"]), maps_url=maps_url(r["lat"], r["lon"]))
        near.append(r)
    near.sort(key=lambda r: (r["trip"], r["km_along_route"], r["id"]))

    # Flag (do not merge) candidates that may be the same site.
    for a in near:
        dups = [b["id"] for b in near if b is not a and
                haversine_km((a["lat"], a["lon"]), (b["lat"], b["lon"])) * 1000 < DUP_M]
        a["_dups"] = dups
    return near, routes


def fetch(refresh):
    rows, routes = candidates(refresh)
    old = {}
    if CANDIDATES.exists():
        with CANDIDATES.open(encoding="utf-8-sig", newline="") as f:
            old = {r["id"]: r for r in csv.DictReader(f)}
    for r in rows:
        prev = old.get(r["id"], {})
        for c in CHECK_COLS:
            r[c] = prev.get(c, "")
        dups = r.pop("_dups")
        if dups and not r["notes"]:
            r["notes"] = "within %d m of %s" % (DUP_M, ", ".join(dups))
    manual = [r for i, r in old.items() if i.startswith("manual")]
    for r in manual:                       # place hand-added rows on the new routes too
        trip, d, along = nearest_trip(float(r["lat"]), float(r["lon"]), routes)
        r.update(trip=trip, km_from_route=round(d, 1), km_along_route=round(along),
                 area=area(float(r["lat"]), float(r["lon"])))
    lost = [i for i, r in old.items() if any(r.get(c) for c in CHECK_COLS)
            and not i.startswith("manual") and i not in {x["id"] for x in rows}]
    rows = sorted(rows + manual, key=lambda r: (r["trip"], float(r["km_along_route"] or 0), r["id"]))
    with CANDIDATES.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows(rows)
    by_source = {}
    for r in rows:
        by_source[r["source"]] = by_source.get(r["source"], 0) + 1
    print(f"Wrote {CANDIDATES.name}: {len(rows)} candidates within {BUFFER_KM} km of a trip route",
          by_source)
    if lost:
        print("Warning: these checked rows are no longer candidates:", ", ".join(lost))


# Areas already searched on PlugShare (2026-11-12/13 screenshots), as
# (south, north, west, east). Circles inside are marked "probably done".
SEARCHED = {"Riyadh-Qassim road": (25.0, 26.6, 42.6, 46.7), "Qassim": (25.6, 26.8, 43.0, 45.1),
            "Madinah": (24.0, 24.95, 39.0, 41.1), "Shaqra-Malham": (24.8, 25.8, 44.6, 46.7),
            "Thuwal-KAEC": (22.1, 22.6, 38.9, 39.8), "north Jeddah": (21.67, 21.92, 38.87, 39.4),
            "Al-Kharj": (24.1, 24.25, 47.15, 47.5)}
CIRCLE_KM, SPACING_KM = 30, 33


def checkpoints():
    """Circles (30 km radius, every 33 km along each trip route) that together
    cover the 25 km band, for searching PlugShare; written to checkpoints.csv.
    A circle near an earlier one (any trip) is left out; circles within 30 km
    of the Riyadh-Jeddah route are already done (T10)."""
    routes = {t: r["coordinates"] for t, r in
              json.loads((RAW / "routes_osrm.json").read_text(encoding="utf-8"))["data"].items()}
    done_route = routes["riyadh-jeddah"]
    old = {}
    if CHECKPOINTS.exists():
        with CHECKPOINTS.open(encoding="utf-8-sig", newline="") as f:
            old = {(r["lat"], r["lon"]): r for r in csv.DictReader(f)}
    out, centres = [], []
    for trip, coords in routes.items():
        cum = [0.0]
        for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
            cum.append(cum[-1] + haversine_km((y1, x1), (y2, x2)))
        km, i = 0.0, 0
        while km <= cum[-1]:
            while cum[i + 1] < km and i < len(cum) - 2:
                i += 1
            f = (km - cum[i]) / ((cum[i + 1] - cum[i]) or 1)
            (x1, y1), (x2, y2) = coords[i], coords[i + 1]
            la, lo = y1 + f * (y2 - y1), x1 + f * (x2 - x1)
            km += SPACING_KM
            if any(haversine_km((la, lo), c) < SPACING_KM * 0.8 for c in centres):
                continue
            centres.append((la, lo))
            if project(la, lo, done_route)[0] <= CIRCLE_KM:
                status = "done (Riyadh-Jeddah, T10)"
            else:
                hit = [n for n, (s_, n_, w, e) in SEARCHED.items() if s_ <= la <= n_ and w <= lo <= e]
                status = f"probably done ({hit[0]} screenshot)" if hit else "to check"
            key = (f"{la:.4f}", f"{lo:.4f}")
            prev = old.get(key, {})
            out.append({"circle": f"c{len(out) + 1:03d}", "trip": trip, "km_along_route": round(km - SPACING_KM),
                        "lat": key[0], "lon": key[1], "radius_km": CIRCLE_KM, "near": area(la, lo),
                        "status": prev.get("status") or status, "maps_url": maps_url(la, lo),
                        "notes": prev.get("notes", "")})
    with CHECKPOINTS.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)
    count = {}
    for r in out:
        k = r["status"].split(" (")[0]
        count[k] = count.get(k, 0) + 1
    print(f"Wrote {CHECKPOINTS.name}: {len(out)} circles", count)


def final():
    with CANDIDATES.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    yes = lambda v: v.strip().lower() in ("yes", "y", "true", "1")  # noqa: E731
    status = {"yes": "open", "y": "open", "true": "open", "1": "open",
              "soon": "coming soon", "coming soon": "coming soon"}
    keep = [r for r in rows if r["exists"].strip().lower() in status and yes(r["dc"])]
    unchecked = sum(1 for r in rows if not r["date_checked"].strip())
    with FINAL.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "lat", "lon", "power_kw", "source", "date_checked", "status"])
        for r in keep:
            w.writerow([r["id"], r["name"] or f"{r['operator']} {r['id']}", r["lat"], r["lon"],
                        r["power_kw"], r["source"], r["date_checked"],
                        status[r["exists"].strip().lower()]])
    n_soon = sum(1 for r in keep if status[r["exists"].strip().lower()] == "coming soon")
    print(f"Wrote {FINAL.name}: {len(keep)} DC chargers ({n_soon} coming soon); "
          f"{unchecked} of {len(rows)} candidates not checked yet")


def attach(nodes_csv, max_km):
    """Attach each charger in chargers.csv to its nearest graph node."""
    with open(nodes_csv, encoding="utf-8-sig", newline="") as f:
        nodes = [(n["node_id"], float(n["lat"]), float(n["lon"])) for n in csv.DictReader(f)]
    if not nodes:
        raise SystemExit(f"{nodes_csv} has no nodes")
    with FINAL.open(encoding="utf-8", newline="") as f:
        chargers = list(csv.DictReader(f))
    out, far = [], []
    for c in chargers:
        lat, lon = float(c["lat"]), float(c["lon"])
        node, km = min(((nid, haversine_km((lat, lon), (nl, no))) for nid, nl, no in nodes),
                       key=lambda x: x[1])
        c.update(node_id=node, node_km=round(km, 2))
        (out if km <= max_km else far).append(c)
    with ON_GRAPH.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(chargers[0].keys()) if chargers else ["id"])
        w.writeheader()
        w.writerows(out)
    print(f"Wrote {ON_GRAPH.name}: {len(out)} of {len(chargers)} chargers attached "
          f"(nearest node within {max_km} km)")
    for c in far:
        print(f"  not attached: {c['id']} {c['name'][:50]} - nearest node {c['node_id']} "
              f"is {c['node_km']} km away")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "fetch":
        fetch("--refresh" in sys.argv)
    elif cmd == "final":
        final()
    elif cmd == "checkpoints":
        checkpoints()
    elif cmd == "attach" and len(sys.argv) > 2:
        max_km = float(sys.argv[sys.argv.index("--max-km") + 1]) if "--max-km" in sys.argv else 5.0
        attach(sys.argv[2], max_km)
    else:
        print(__doc__)
