"""T08 check: the planner can look up T(place, hour) for the summer and the
winter day, the values are plausible, and a cell's Tfun works in the planner.

Needs the tables from `python data/temperature/era5.py build` (committed in
data/temperature/), not the raw ERA5 downloads.
"""
import _path  # noqa: F401  (puts src/ on the import path)
import planner  # noqa: E402
from planner import drive_cost
from temperature import Temperatures, HOURS

RIYADH = (24.7136, 46.6753)
JEDDAH = (21.4858, 39.1925)
TAIF_ROAD = (21.60, 40.30)        # on the escarpment, north of Taif

summer = Temperatures.load("summer")
winter = Temperatures.load("winter")
print(f"summer day {summer.date}, winter day {winter.date}")

for name, temps, lo, hi in [("summer", summer, 20, 52), ("winter", winter, 0, 32)]:
    for place, (la, lo_) in [("Riyadh", RIYADH), ("Jeddah", JEDDAH), ("Taif road", TAIF_ROAD)]:
        c = temps.cell(la, lo_)
        assert len(c.hourly) == HOURS and None not in c.hourly, (name, place)
        tmin, tmax = min(c.hourly[:24]), max(c.hourly[:24])
        hot_h = c.hourly[:24].index(tmax)
        print(f"  {name} {place:9s}: {tmin:5.1f} .. {tmax:5.1f} C, hottest at {hot_h:02d}:00 local")
        assert lo <= tmin <= tmax <= hi, (name, place, tmin, tmax)

# summer is hotter than winter everywhere we look (48 h means; coastal Jeddah
# has the smallest gap, about 9 C)
mean = lambda c: sum(c.hourly) / len(c.hourly)
for la, lo_ in (RIYADH, JEDDAH, TAIF_ROAD):
    assert mean(summer.cell(la, lo_)) > mean(winter.cell(la, lo_)) + 6

# in summer, Riyadh's afternoon is hotter than its night (local time is right)
r = summer.cell(*RIYADH)
assert r(15 * 60) > r(5 * 60) + 5, (r(15 * 60), r(5 * 60))

# interpolation between hours, and the Tfun is usable by the planner's caches
assert min(r(600), r(660)) <= r(630) <= max(r(600), r(660))
assert summer.cell(*RIYADH) is summer.tfun(*RIYADH)
used = drive_cost(100, 55, 14 * 60, r) / planner.BATTERY_STEPS    # in percent
print(f"  100 km from Riyadh at 14:00 on the summer day uses {used:g}% battery")
assert 20 <= used <= 26

# T(segment, hour) table for segments given by their midpoints
rows = summer.segment_table([("seg_a", *RIYADH), ("seg_b", *JEDDAH)])
assert len(rows) == 2 * HOURS and rows[0][0] == "seg_a"
print("ok")
