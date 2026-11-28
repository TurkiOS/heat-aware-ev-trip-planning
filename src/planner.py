"""
Prototype of the heat-aware EV trip planner (CS220 project).

State      : (node, battery in 0.1 % steps, time in minutes)
Actions    : drive an edge, charge to a target %, wait 15/60/120 min
Cost       : elapsed time (minutes)
Goal       : reach the destination with battery >= reserve
Heat       : driving energy uses phi(T) over the hours you drive;
             charging power uses P(b, T) at the hour you charge.
             T is one Tfun(t) for the whole trip, or a Climate with its
             own Tfun per road piece and per charger (T11).

Planners
  P1 : assumes 25 C all day, no waiting (today's exact planners)
  P2 : real hourly temperature, no waiting (classic time-dependent)
  P3 : real hourly temperature + waiting (ours)
"""
import functools
import heapq
import math

# ---------------------------------------------------------------- vehicle
# Battery size and P_MAX_KW are design choices: a modern long-range EV.
# BASE_KWH_PER_KM is checked against the Iora & Tribioli 2019 body model
# (Table 1, p. 5; rolling resistance Eq. 1, p. 3) at 110 km/h and 25 C:
# 0.177 kWh/km, within 4 % (worked out in docs/T07-heat-numbers.md).
CAP_KWH = 75.0            # battery capacity
UNIT = CAP_KWH / 100.0    # kWh per 1 % of battery
BASE_KWH_PER_KM = 0.17    # energy use at 110 km/h, 20-25 C
RESERVE = 10              # % that must remain on arrival anywhere
P_MAX_KW = 150.0          # fastest charging power anywhere, any temperature
CHARGE_TARGETS = [50, 60, 70, 80, 90, 100]
WAITS = [15, 60, 120]     # 15 = one slot, so any later slot is reachable
HORIZON_MIN = 48 * 60     # never plan more than 48 h past departure
SLOT = 15                 # time is rounded up to 15-minute slots
BATTERY_STEPS = 10        # battery units per 1 %: 10 = 0.1 % steps (default), 1 = whole percent
                          # (change with set_battery_steps; the API stays in %)


def up(minutes):
    """Round a duration up to whole time slots (conservative)."""
    return SLOT * math.ceil(minutes / SLOT - 1e-9)

# ------------------------------------------------------------ heat models
# Sources (task T07; details and checks in docs/T07-heat-numbers.md):
#   [Hamwi] Hamwi, Rushby, Mahdy, Bahaj 2022, Energies 15(9):3178.
#   [Iora]  Iora & Tribioli 2019, World Electric Vehicle Journal 10(1):2.
#   [HBKU]  Krama, Kamal, Sezer, Bayhan 2026, Energy Conv. & Mgmt: X 31:101960
#           (abstract only: the full text could not be opened).
#   [ABB]   ABB Terra 360 UL data sheet, doc. 9AKK108468A2521, p. 2.
#   [INL]   Idaho National Laboratory, INL/MIS-16-38450 (2013 Nissan Leaf,
#           DC fast charging at 0, 25 and 50 C), pp. 1-2 and 15-16.
#   [T04]   Our gap statement on Grading Essentials (Notion).
#
# phi(T): driving-energy multiplier at highway speed, 1.0 at 20-25 C.
#
# Hot side.  [Hamwi] Table 5 (p. 10) gives the modelled energy intensity of
# a Chevrolet Bolt in Kuwait by temperature (minimum 130 Wh/km at 22.8 C,
# p. 8). Those are city trips with speed not recorded (p. 5), so the +37 %
# they give at 44 C vs 25 C is far above a highway figure; at highway speed
# the air-conditioning load is a smaller share of the total. [T04] puts the
# highway penalty at +5..12 % at 44 C vs 25 C. We keep Hamwi's shape and
# scale it so that phi(44 C) = 1 + HOT_PENALTY_44, the middle of that
# range. T16's sensitivity test varies HOT_PENALTY_44 via set_heat_model().
#
# Cold side.  [Iora] (Eq. 7, p. 6) model the auxiliary load as linear in
# temperature, 6 kW at -15 C down to 0.2 kW at 20 C (heating only). The
# extra load over 0.2 kW, divided by the base driving power at V_REF_KMH,
# gives phi below 20 C. (That car has a resistive heater; heat pumps use
# less, so this side is conservative. Our winter days are 12-24 C.)
HOT_PENALTY_44 = 0.085                     # [T04]: +5..12 % at 44 C, midpoint
_HAMWI_WH_PER_KM = [(25, 131), (30, 139), (35, 153), (40, 168),
                    (45, 182), (50, 191)]  # [Hamwi] Table 5, p. 10
AUX_COLD_KW = (-15.0, 6.0)                 # [Iora] Eq. 7: 6 kW at -15 C ...
AUX_BASE_KW = (20.0, 0.2)                  # ... down to 0.2 kW at 20 C
V_REF_KMH = 110                            # highway speed phi is defined at


def _hamwi_city(T):
    """Hamwi's Wh/km at T (25-50 C), linear between the Table 5 rows,
    held at the 50 C value above 50 C."""
    pts = _HAMWI_WH_PER_KM
    if T <= pts[0][0]:
        return pts[0][1]
    for (t0, e0), (t1, e1) in zip(pts, pts[1:]):
        if T <= t1:
            return e0 + (e1 - e0) * (T - t0) / (t1 - t0)
    return pts[-1][1]


def _phi_exact(T, hot_penalty_44):
    if T > 25:
        scale = hot_penalty_44 / (_hamwi_city(44) / _hamwi_city(25) - 1.0)
        return 1.0 + scale * (_hamwi_city(T) / _hamwi_city(25) - 1.0)
    if T >= 20:
        return 1.0
    (tc, pc), (tb, pb) = AUX_COLD_KW, AUX_BASE_KW
    extra_kw = (pc - pb) * (tb - max(T, tc)) / (tb - tc)
    return 1.0 + extra_kw / (BASE_KWH_PER_KM * V_REF_KMH)


def _build_phi(hot_penalty_44):
    """phi as a table every 5 C from -15 to 50 C (interpolated in between)."""
    return [(T, round(_phi_exact(T, hot_penalty_44), 4)) for T in range(-15, 51, 5)]


_PHI = _build_phi(HOT_PENALTY_44)
PHI_MIN = min(p for _, p in _PHI)          # used by h2; must stay a lower bound


def phi(T):
    if T <= _PHI[0][0]:
        return _PHI[0][1]
    for (t0, p0), (t1, p1) in zip(_PHI, _PHI[1:]):
        if T <= t1:
            return p0 + (p1 - p0) * (T - t0) / (t1 - t0)
    return _PHI[-1][1]


# Charging power P(b, T) = vehicle curve(b) x charger derating(T).
#
# Vehicle side.  Full power below 80 %, then a linear taper to 40 kW at 100 %
# (prototype curve; P_MAX_KW is our car's limit, a design choice). [INL]
# fast-charged four Leafs at 0, 25 and 50 C ambient: at 0 C charging was
# clearly slowest, but at 50 C it was not clearly slower than at 25 C (total
# times mixed in the first round, slightly faster in the second; pp. 1-2,
# 15-16). So the vehicle curve does not depend on T in our 12-50 C range.
#
# Charger side.  [ABB] p. 2: operating range -35..+55 C, "de-rating
# characteristic applies from 40 C" (the amount is not given). [HBKU]
# abstract: an air-cooled DC fast charger in Qatar (15-55 C ambient) derated
# sharply as its rectifier neared 55 C; the same SoC window took 169 min in
# extreme summer vs 86 min in winter, i.e. about half the average power
# (86 / 169 = 0.51). We derate linearly from 1.0 at DERATE_START_C to
# DERATE_MIN at DERATE_FULL_C and hold it above. DERATE_FULL_C = 50 C is OUR
# ASSUMPTION for "extreme summer" (the abstract gives no session ambient);
# T16's sensitivity test varies it.
TAPER_START = 80                           # % where the vehicle taper starts
TAPER_END_KW = 40.0                        # kW at 100 %
DERATE_START_C = 40.0                      # [ABB] p. 2
DERATE_FULL_C = 50.0                       # assumption, see above
DERATE_MIN = 86.0 / 169.0                  # [HBKU] abstract: 86 vs 169 min


def charger_derate(T):
    if T <= DERATE_START_C:
        return 1.0
    if T >= DERATE_FULL_C:
        return DERATE_MIN
    return 1.0 - (1.0 - DERATE_MIN) * (T - DERATE_START_C) / (DERATE_FULL_C - DERATE_START_C)


def charge_power(b, T):
    """kW at battery b % and ambient temperature T (never above P_MAX_KW)."""
    if b < TAPER_START:
        p = P_MAX_KW
    else:
        p = P_MAX_KW - (P_MAX_KW - TAPER_END_KW) * (b - TAPER_START) / (100 - TAPER_START)
    return p * charger_derate(T)


def set_heat_model(hot_penalty_44=None, derate_start_c=None, derate_full_c=None,
                   derate_min=None):
    """Change the heat numbers (for the sensitivity test) and clear caches."""
    global HOT_PENALTY_44, _PHI, PHI_MIN, DERATE_START_C, DERATE_FULL_C, DERATE_MIN
    if hot_penalty_44 is not None:
        HOT_PENALTY_44 = hot_penalty_44
        _PHI = _build_phi(HOT_PENALTY_44)
        PHI_MIN = min(p for _, p in _PHI)
    if derate_start_c is not None:
        DERATE_START_C = derate_start_c
    if derate_full_c is not None:
        DERATE_FULL_C = derate_full_c
    if derate_min is not None:
        DERATE_MIN = derate_min
    drive_cost.cache_clear()
    charge_time.cache_clear()


def set_battery_steps(steps):
    """Battery units per 1 % (1 = whole percent, 10 = 0.1 %); clears caches."""
    global BATTERY_STEPS
    BATTERY_STEPS = int(steps)
    drive_cost.cache_clear()
    charge_time.cache_clear()


def diurnal(t_min_c, t_max_c, coolest_hour=5.0, hottest_hour=15.0):
    """Temperature as a function of minutes since day-0 midnight."""
    def T(t_minutes):
        h = (t_minutes / 60.0) % 24.0
        if coolest_hour <= h <= hottest_hour:          # warming
            x = (h - coolest_hour) / (hottest_hour - coolest_hour)
        else:                                          # cooling
            span = 24 - (hottest_hour - coolest_hour)
            d = (h - hottest_hour) % 24
            x = 1 - d / span
        return t_min_c + (t_max_c - t_min_c) * (0.5 - 0.5 * math.cos(math.pi * x))
    return T


FLAT_25 = lambda t: 25.0   # what P1 assumes


class Climate:
    """Temperatures that differ by place (T11): each road piece and each
    charger has its own Tfun(t). Pass a Climate wherever a Tfun is expected;
    a plain Tfun still means one temperature for the whole trip.

    edge_tfun: (u, v) -> Tfun used while driving that road piece
    node_tfun: node   -> Tfun used while charging there
    The Tfuns should be shared objects (one per ERA5 cell, say), because
    drive_cost and charge_time cache on them.
    """

    def __init__(self, edge_tfun, node_tfun, label=""):
        self.edge_tfun = edge_tfun
        self.node_tfun = node_tfun
        self.label = label

    def __repr__(self):
        return f"Climate({self.label})"


def edge_T(Tfun, u, v):
    """The Tfun for driving road piece u -> v."""
    return Tfun.edge_tfun[(u, v)] if isinstance(Tfun, Climate) else Tfun


def node_T(Tfun, node):
    """The Tfun for charging at node."""
    return Tfun.node_tfun[node] if isinstance(Tfun, Climate) else Tfun


# ------------------------------------------------------- action physics
@functools.lru_cache(maxsize=None)
def drive_cost(dist_km, minutes, t_start, Tfun):
    """Battery units used (rounded up, conservative) driving an edge from
    t_start. One unit is 1 % / BATTERY_STEPS (1 % by default)."""
    steps = max(1, minutes // 5)
    avg_phi = sum(phi(Tfun(t_start + (i + 0.5) * minutes / steps))
                  for i in range(steps)) / steps
    kwh = BASE_KWH_PER_KM * dist_km * avg_phi
    return math.ceil(kwh / (UNIT / BATTERY_STEPS) - 1e-9)


@functools.lru_cache(maxsize=None)
def charge_time(b_from, b_to, t_start, Tfun):
    """Minutes (rounded up) to charge from battery unit b_from to b_to
    (percent when BATTERY_STEPS = 1) starting at t_start."""
    t = float(t_start)
    step_kwh = UNIT / BATTERY_STEPS
    for u in range(b_from, b_to):
        t += step_kwh / charge_power(u / BATTERY_STEPS, Tfun(t)) * 60.0
    return math.ceil(t - t_start - 1e-9)


# ------------------------------------------------------------- the graph
class Graph:
    def __init__(self):
        self.edges = {}       # u -> list of (v, km, minutes)
        self.chargers = set()
        self.wait_places = None   # where waiting is allowed; None = chargers

    def can_wait(self, node):
        places = self.chargers if self.wait_places is None else self.wait_places
        return node in places

    def add_road(self, u, v, km, speed_kmh=110):
        minutes = max(1, round(km / speed_kmh * 60))
        self.edges.setdefault(u, []).append((v, km, minutes))
        self.edges.setdefault(v, []).append((u, km, minutes))

    def nodes(self):
        return set(self.edges)


def reverse_dijkstra(g, goal, weight):
    dist = {goal: 0.0}
    pq = [(0.0, goal)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, km, mins in g.edges.get(u, []):
            nd = d + weight(km, mins)
            if nd < dist.get(v, float("inf")):
                dist[v] = nd
                heapq.heappush(pq, (nd, v))
    return dist


def make_h2(g, goal):
    """h2(v, b) = D(v) + max(0, Emin(v) - (b - r)) / Pmax, in minutes."""
    D = reverse_dijkstra(g, goal, lambda km, mins: mins)
    E = reverse_dijkstra(g, goal, lambda km, mins: BASE_KWH_PER_KM * km * PHI_MIN)

    def h(node, b):
        if node not in D:
            return float("inf")
        deficit = max(0.0, E[node] - (b - RESERVE) * UNIT)
        return D[node] + deficit / P_MAX_KW * 60.0
    return h


ZERO_H = lambda node, b: 0.0


# ------------------------------------------------------------- the search
def successors(g, state, Tfun, allow_wait, t0):
    """Every action is cut off at the 48 h horizon, so a trip with no
    feasible plan still finishes (otherwise drive-charge loops never end)."""
    node, b, t = state                     # b in battery units
    for v, km, mins in g.edges.get(node, []):
        used = drive_cost(km, mins, t, edge_T(Tfun, node, v))
        step = up(mins)
        if b - used >= RESERVE * BATTERY_STEPS and t + step - t0 <= HORIZON_MIN:
            yield ("drive", v), (v, b - used, t + step), step
    if node in g.chargers:
        T_here = node_T(Tfun, node)
        for target in CHARGE_TARGETS:
            tu = target * BATTERY_STEPS
            if tu > b:
                dt = up(charge_time(b, tu, t, T_here))
                if t + dt - t0 <= HORIZON_MIN:
                    yield ("charge", target), (node, tu, t + dt), dt
    if allow_wait and g.can_wait(node):
        for w in WAITS:
            if t + w - t0 <= HORIZON_MIN:
                yield ("wait", w), (node, b, t + w), w


def search(g, start, goal, b0, t0, Tfun, h=ZERO_H, allow_wait=True,
           check_consistency=False, dominance=None):
    """A* (UCS when h = 0). Returns dict with cost, plan, expansions.

    dominance: skip a state if the same place was already expanded EARLIER
    with AT LEAST as much battery.
      "safe" (default with waiting): only at places where waiting is allowed,
             because there the earlier visit can wait. Never loses a plan.
             At the other places (T17): skip a state if the same place at
             the SAME time was already reached with at least as much battery.
             From there only drives follow (no waiting, no charging), and
             a drive's cost depends only on the clock, so the fuller state
             can do every continuation at the same times. Never changes the
             optimal cost (it may pick another plan of the same cost); on
             the long trips it removes most states (up to 812 battery levels
             per place and time between two chargers on Jeddah-Dammam).
      "fifo": everywhere. This is the classic "arriving earlier is never
             worse" assumption; used for baseline P2. Can miss plans in heat.
      False : no pruning.
    """
    if dominance is None:
        dominance = "safe" if allow_wait else False
    S = BATTERY_STEPS
    hu = h if S == 1 else (lambda n, u: h(n, u / S))   # h takes percent
    s0 = (start, round(b0 * S), t0)
    pq = [(hu(start, s0[1]), 0, s0)]
    parent = {s0: None}
    closed = set()
    front = {}                # node -> [(battery, time)] expanded there
    level = {}                # (node, time) -> most battery pushed there (no-wait places)
    expansions = 0
    violations = 0
    pruned = 0
    while pq:
        f, gcost, s = heapq.heappop(pq)
        if s in closed:
            continue
        node, b, t = s
        came_by_wait = parent[s] is not None and parent[s][1][0] == "wait"
        # States reached by waiting are never pruned: they are how an
        # earlier, dominating visit carries on to a later time.
        prune_here = (dominance == "fifo" or
                      (dominance == "safe" and g.can_wait(node)))
        if prune_here and not came_by_wait and any(
                bb >= b and tt <= t for bb, tt in front.get(node, ())):
            pruned += 1
            continue
        closed.add(s)
        if prune_here:
            front.setdefault(node, []).append((b, t))
        expansions += 1
        if node == goal and b >= RESERVE * S:
            plan = []
            while parent[s] is not None:
                prev, action = parent[s]
                plan.append(action)
                s = prev
            return {"cost": gcost, "plan": plan[::-1], "expansions": expansions,
                    "violations": violations, "pruned": pruned}
        for action, s2, step in successors(g, s, Tfun, allow_wait, t0):
            if check_consistency and hu(node, b) > step + hu(s2[0], s2[1]) + 1e-9:
                violations += 1
            if s2 in closed:
                continue
            if dominance == "safe" and not g.can_wait(s2[0]):
                key = (s2[0], s2[2])
                if level.get(key, -1) >= s2[1]:
                    pruned += 1        # same place, same time, no more battery
                    continue
                level[key] = s2[1]
            g2 = gcost + step
            if s2 not in parent:
                parent[s2] = (s, action)
                heapq.heappush(pq, (g2 + hu(s2[0], s2[1]), g2, s2))
            elif action[0] == "wait" and parent[s2][1][0] != "wait":
                # same state (so same cost) also reachable by waiting:
                # mark it as wait-reached so it is not pruned
                parent[s2] = (s, action)
                heapq.heappush(pq, (g2 + hu(s2[0], s2[1]), g2, s2))
    return {"cost": None, "plan": None, "expansions": expansions,
            "violations": violations, "pruned": pruned}


# ------------------------------------------------------------ simulation
def simulate(g, plan, start, b0, t0, Tfun):
    """Replay a plan under the real temperatures.
    stranded: battery below 0 %;  unsafe: battery below the reserve.
    Battery values in the result are in percent."""
    S = BATTERY_STEPS
    pct = (lambda u: u) if S == 1 else (lambda u: u / S)
    node, b, t = start, round(b0 * S), t0
    lowest = b
    for kind, arg in plan:
        if kind == "drive":
            km, mins = next((k, m) for v, k, m in g.edges[node] if v == arg)
            b -= drive_cost(km, mins, t, edge_T(Tfun, node, arg))
            t += up(mins)
            node = arg
            lowest = min(lowest, b)
            if b < 0:
                return {"ok": False, "safe": False, "time": t - t0,
                        "stranded_at": node, "lowest": pct(lowest)}
        elif kind == "charge":
            if arg * S > b:
                t += up(charge_time(b, arg * S, t, node_T(Tfun, node)))
                b = arg * S
        elif kind == "wait":
            t += arg
    return {"ok": True, "safe": lowest >= RESERVE * S, "time": t - t0,
            "final_battery": pct(b), "lowest": pct(lowest)}
