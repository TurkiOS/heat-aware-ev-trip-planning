"""
Hourly air temperature along the corridor from ERA5 (task T08).

The tables are built by data/temperature/era5.py. Each covers one local day
plus the next (48 hours, Saudi time = UTC+3), so trips that run past midnight
still have temperatures:

    date,local_hour,lat,lon,t_c        local_hour 0..47 from the day's 00:00

Use from the planner:

    temps = Temperatures.load("summer")         # or "winter", or a date
    temps.at(lat, lon, t_minutes)               # deg C, nearest ERA5 cell
    Tfun = temps.tfun(lat, lon)                 # Tfun(t) for that place

Time t is minutes since local midnight of the table's day, the planner's
convention (t = 27 * 60 is 03:00 the next morning). Between whole hours the
value is interpolated linearly; past hour 47 it is held at hour 47.

Only the Python 3 standard library is used.
"""
import csv
import math
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "temperature"
GRID_DEG = 0.25           # ERA5 grid spacing
HOURS = 72                # T17's tables; T08's had 48 (both load)


class CellTemps:
    """Tfun for one ERA5 cell: t (minutes since local midnight) -> deg C.
    Hashable by identity, so the planner's lru_caches work with it."""

    def __init__(self, hourly, label=""):
        self.hourly = hourly
        self.label = label

    def __call__(self, t_minutes):
        h = t_minutes / 60.0
        if h <= 0:
            return self.hourly[0]
        if h >= len(self.hourly) - 1:
            return self.hourly[-1]
        i = int(h)
        f = h - i
        return self.hourly[i] + (self.hourly[i + 1] - self.hourly[i]) * f

    def __repr__(self):
        return f"CellTemps({self.label})"


class Temperatures:
    def __init__(self, date, cells):
        self.date = date
        self.cells = cells                    # (lat, lon) -> CellTemps
        lats = sorted({la for la, _ in cells})
        lons = sorted({lo for _, lo in cells})
        self.lat_range = (lats[0], lats[-1])
        self.lon_range = (lons[0], lons[-1])

    @classmethod
    def load(cls, which):
        """which: "summer", "winter", or a date "YYYY-MM-DD"."""
        if which in ("summer", "winter"):
            with open(DATA / "days.csv", newline="", encoding="utf-8") as f:
                which = next(r["date"] for r in csv.DictReader(f) if r["season"] == which)
        hourly = {}
        with open(DATA / f"era5_{which}.csv", newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                key = (float(r["lat"]), float(r["lon"]))
                hourly.setdefault(key, {})[int(r["local_hour"])] = float(r["t_c"])
        hourly = {k: [v[h] for h in range(len(v))] for k, v in hourly.items()}
        cells = {k: CellTemps(v, f"{which} {k[0]:.2f}N {k[1]:.2f}E") for k, v in hourly.items()}
        return cls(which, cells)

    def cell(self, lat, lon):
        """The nearest ERA5 cell's Tfun (grid points are multiples of 0.25 deg)."""
        la = min(max(round(lat / GRID_DEG) * GRID_DEG, self.lat_range[0]), self.lat_range[1])
        lo = min(max(round(lon / GRID_DEG) * GRID_DEG, self.lon_range[0]), self.lon_range[1])
        return self.cells[(round(la, 2), round(lo, 2))]

    def covers(self, lat, lon, margin=None):
        """Is (lat, lon) inside the table's grid (within half a cell, or
        within `margin` degrees: cell() then uses the nearest edge cell)?"""
        h = GRID_DEG / 2 if margin is None else margin
        return (self.lat_range[0] - h <= lat <= self.lat_range[1] + h and
                self.lon_range[0] - h <= lon <= self.lon_range[1] + h)

    def tfun(self, lat, lon):
        return self.cell(lat, lon)

    def at(self, lat, lon, t_minutes):
        return self.cell(lat, lon)(t_minutes)

    def segment_table(self, segments):
        """Rows (segment_id, local_hour, t_c) for segments given as
        (segment_id, mid_lat, mid_lon): T(segment, hour)."""
        rows = []
        for seg_id, la, lo in segments:
            c = self.cell(la, lo)
            rows += [(seg_id, h, c.hourly[h]) for h in range(len(c.hourly))]
        return rows


def corridor_range(temps, points):
    """(min, max) deg C over the given (lat, lon) points and all 48 hours."""
    lo, hi = math.inf, -math.inf
    for la, lon in points:
        c = temps.cell(la, lon)
        lo, hi = min(lo, min(c.hourly)), max(hi, max(c.hourly))
    return lo, hi
