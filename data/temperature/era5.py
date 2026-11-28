"""
ERA5 hourly 2 m temperature for the trips' road network (task T08; widened
to the 6 cities of data/cities.csv and 72 hours in T17-T18).

    python data/temperature/era5.py download [--year 2025]
        Request "ERA5 hourly data on single levels", 2 m temperature, for
        July and January of that year over 21-27 N, 38.5-47.5 E, and save
        raw/era5_t2m_YYYY_MM.nc. Needs a Copernicus CDS account with the
        ERA5 licence accepted, and the API key in .cdsapirc at the repo root
        (gitignored; two lines: "url: https://cds.climate.copernicus.eu/api"
        and "key: <your key>"). Requests can wait in the CDS queue for a while.

    python data/temperature/era5.py build
        Pick the two days the experiments use and write their tables:
          summer = the July day with the highest corridor-average daily maximum
          winter = the median January day by corridor-average daily mean
        For each day, era5_<date>.csv has every grid cell for 48 local hours
        (Saudi time, UTC+3, from 00:00 on that day), and days.csv lists the
        two days with their corridor min/max. src/temperature.py reads them.

"The corridor" here is the OSRM Riyadh-Jeddah route from T10
(data/chargers/raw/route_osrm.json), sampled every 10 km.

Needs: cdsapi (download), xarray + netCDF4 (build). See requirements.txt.
ERA5: Hersbach et al. 2020, doi:10.24381/cds.adbb2d47. Contains modified
Copernicus Climate Change Service information.
"""
import argparse
import csv
import json
import math
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
RAW = HERE / "raw"
ROUTES = ROOT / "data" / "chargers" / "raw" / "routes_osrm.json"   # all trips (T17)
AREA = [27.25, 38.25, 20.5, 50.5] # N, W, S, E: the routes of data/trips.csv with 0.75 deg
                                  # to spare (T18; T08 used 27, 38.5, 21, 47.5 for
                                  # Riyadh-Jeddah). Files downloaded for a larger area
                                  # (T17: 29.5, 35.5, 16, 50.5) are cropped to it by build.
UTC_OFFSET_H = 3                  # Saudi Arabia, no daylight saving
HOURS = 72                        # a day and the next two: departures up to 23:00
                                  # plus the planner's 48 h horizon (T08 used 48)
# T17 keeps T08's two days so results stay comparable with Riyadh-Jeddah;
# set to None to pick them again (hottest July day / median January day).
DAYS = {"summer": "2025-07-23", "winter": "2025-01-12"}


def download(year):
    rc = ROOT / ".cdsapirc"
    if not rc.exists():
        sys.exit(f"missing {rc}: put your CDS API key there (see the docstring)")
    os.environ["CDSAPI_RC"] = str(rc)
    import cdsapi
    client = cdsapi.Client()
    RAW.mkdir(exist_ok=True)
    for month in ("07", "01"):
        out = RAW / f"era5_t2m_{year}_{month}_saudi.nc"
        if out.exists():
            print(f"have {out.name}")
            continue
        # one extra day on each side would need other months; the build step
        # only uses days whose 72 local hours lie inside the month
        client.retrieve("reanalysis-era5-single-levels", {
            "product_type": ["reanalysis"],
            "variable": ["2m_temperature"],
            "year": [str(year)], "month": [month],
            "day": [f"{d:02d}" for d in range(1, 32)],
            "time": [f"{h:02d}:00" for h in range(24)],
            "data_format": "netcdf", "download_format": "unarchived",
            "area": AREA,
        }, str(out))
        print(f"saved {out.name}")


def route_points(step_km=10):
    """Points every step_km along every trip's OSRM route."""
    pts = []
    for r in json.loads(ROUTES.read_text(encoding="utf-8"))["data"].values():
        coords = r["coordinates"]                           # [lon, lat]
        pts.append((coords[0][1], coords[0][0]))
        acc = 0.0
        for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
            dx = (x2 - x1) * 111.32 * math.cos(math.radians((y1 + y2) / 2))
            acc += math.hypot(dx, (y2 - y1) * 110.57)
            if acc >= step_km:
                pts.append((y2, x2))
                acc = 0.0
    return pts


def load_local(path):
    """DataArray of deg C with a 'local' time coordinate (UTC + 3 h)."""
    import xarray as xr
    ds = xr.open_dataset(path)
    tname = "valid_time" if "valid_time" in ds.dims else "time"
    da = (ds["t2m"] - 273.15).rename({tname: "time"})
    da = da.assign_coords(local=da["time"] + __import__("numpy").timedelta64(UTC_OFFSET_H, "h"))
    return da.swap_dims({"time": "local"})


def corridor_series(da, pts):
    """Corridor average over the route points, one value per local hour."""
    import xarray as xr
    lat = xr.DataArray([p[0] for p in pts], dims="p")
    lon = xr.DataArray([p[1] for p in pts], dims="p")
    return da.sel(latitude=lat, longitude=lon, method="nearest").mean("p")


def full_days(series):
    """Local dates whose HOURS hours are all in the data."""
    import pandas as pd
    t = pd.DatetimeIndex(series["local"].values)
    have = set(t)
    days = sorted({ts.normalize() for ts in t})
    return [d for d in days
            if all(d + pd.Timedelta(hours=h) in have for h in range(HOURS))]


def pick(series, days, how):
    import pandas as pd
    import numpy as np
    s = series.to_series()
    scores = {}
    for d in days:
        day = s[(s.index >= d) & (s.index < d + pd.Timedelta(hours=24))]
        scores[d] = day.max() if how == "hottest" else day.mean()
    if how == "hottest":
        return max(scores, key=scores.get)
    order = sorted(scores, key=scores.get)
    return order[len(order) // 2]                       # median


def write_day(da, day, season, pts):
    import pandas as pd
    hours = [day + pd.Timedelta(hours=h) for h in range(HOURS)]
    n, w, s, e = AREA                                   # ERA5 latitudes run north to south
    sub = da.sel(local=hours).sel(latitude=slice(n, s), longitude=slice(w, e))
    out = HERE / f"era5_{day.date()}.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["date", "local_hour", "lat", "lon", "t_c"])
        vals = sub.values                                 # (hour, lat, lon)
        for h in range(HOURS):
            for i, la in enumerate(sub["latitude"].values):
                for j, lo in enumerate(sub["longitude"].values):
                    w.writerow([day.date(), h, f"{la:.2f}", f"{lo:.2f}", f"{vals[h, i, j]:.1f}"])
    c = corridor_series(sub, pts)
    import xarray as xr
    lat = xr.DataArray([p[0] for p in pts], dims="p")
    lon = xr.DataArray([p[1] for p in pts], dims="p")
    on_route = sub.sel(latitude=lat, longitude=lon, method="nearest")
    first24 = on_route.isel(local=slice(0, 24))
    print(f"  {season}: {day.date()}  corridor mean {float(c[:24].mean()):.1f} C, "
          f"route cells {float(first24.min()):.1f}..{float(first24.max()):.1f} C  -> {out.name}")
    return {"season": season, "date": str(day.date()),
            "route_min_c": f"{float(first24.min()):.1f}",
            "route_max_c": f"{float(first24.max()):.1f}",
            "corridor_mean_c": f"{float(c[:24].mean()):.1f}",
            "hottest_hour": int(c[:24].argmax()), "coolest_hour": int(c[:24].argmin())}


def build(year):
    pts = route_points()
    rows = []
    for month, season, how in (("07", "summer", "hottest"), ("01", "winter", "median")):
        path = RAW / f"era5_t2m_{year}_{month}_saudi.nc"
        if not path.exists():
            sys.exit(f"missing {path}: run download first")
        da = load_local(path)
        series = corridor_series(da, pts)
        days = full_days(series)
        if DAYS:
            import pandas as pd
            day = pd.Timestamp(DAYS[season])
            assert day in days, f"{day.date()} does not have {HOURS} hours in the data"
        else:
            day = pick(series, days, how)
        rows.append(write_day(da, day, season, pts))
    with open(HERE / "days.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print("wrote days.csv")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["download", "build"])
    ap.add_argument("--year", type=int, default=2025)
    a = ap.parse_args()
    download(a.year) if a.cmd == "download" else build(a.year)
