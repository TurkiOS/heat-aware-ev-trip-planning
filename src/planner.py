"""
Prototype of the heat-aware EV trip planner (CS220 project).

State      : (node, battery %, time in minutes)
Actions    : drive an edge, charge to a target %, wait 30/60/120 min
Cost       : elapsed time (minutes)
Goal       : reach the destination with battery >= reserve
Heat       : driving energy uses phi(T) over the hours you drive;
             charging power uses P(b, T) at the hour you charge.

Planners
  P1 : assumes 25 C all day, no waiting (today's exact planners)
  P2 : real hourly temperature, no waiting (classic time-dependent)
  P3 : real hourly temperature + waiting (ours)
"""
import functools
import heapq
import math

# ---------------------------------------------------------------- vehicle
CAP_KWH = 75.0            # battery capacity
UNIT = CAP_KWH / 100.0    # kWh per 1 % of battery
BASE_KWH_PER_KM = 0.17    # energy use at ~25 C
RESERVE = 10              # % that must remain on arrival anywhere
P_MAX_KW = 150.0          # fastest charging power anywhere, any temperature
CHARGE_TARGETS = [50, 60, 70, 80, 90, 100]
WAITS = [15, 60, 120]     # 15 = one slot, so any later slot is reachable
HORIZON_MIN = 48 * 60     # never plan more than 48 h past departure
SLOT = 15                 # time is rounded up to 15-minute slots


def up(minutes):
    """Round a duration up to whole time slots (conservative)."""
    return SLOT * math.ceil(minutes / SLOT - 1e-9)

# ------------------------------------------------------------ heat models
# phi(T): energy multiplier vs temperature (shape after Hamwi et al. 2022)
_PHI = [(0, 1.25), (10, 1.12), (15, 1.05), (20, 1.0), (25, 1.0),
        (30, 1.06), (35, 1.13), (40, 1.22), (45, 1.30), (50, 1.40)]
PHI_MIN = min(p for _, p in _PHI)


def phi(T):
    if T <= _PHI[0][0]:
        return _PHI[0][1]
    for (t0, p0), (t1, p1) in zip(_PHI, _PHI[1:]):
        if T <= t1:
            return p0 + (p1 - p0) * (T - t0) / (t1 - t0)
    return _PHI[-1][1]


def charge_power(b, T):
    """kW at battery b % and temperature T: taper above 80 %, derate in heat."""
    if b < 80:
        p = P_MAX_KW
    else:
        p = P_MAX_KW - (P_MAX_KW - 40.0) * (b - 80) / 20.0
    if T > 35:
        p *= max(0.5, 1.0 - 0.03 * (T - 35))
    return p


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


# ------------------------------------------------------- action physics
@functools.lru_cache(maxsize=None)
def drive_cost(dist_km, minutes, t_start, Tfun):
    """Battery % used (rounded up, conservative) driving an edge from t_start."""
    steps = max(1, minutes // 5)
    avg_phi = sum(phi(Tfun(t_start + (i + 0.5) * minutes / steps))
                  for i in range(steps)) / steps
    kwh = BASE_KWH_PER_KM * dist_km * avg_phi
    return math.ceil(kwh / UNIT - 1e-9)


@functools.lru_cache(maxsize=None)
def charge_time(b_from, b_to, t_start, Tfun):
    """Minutes (rounded up) to charge from b_from % to b_to % starting at t_start."""
    t = float(t_start)
    for b in range(b_from, b_to):
        t += UNIT / charge_power(b, Tfun(t)) * 60.0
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
    node, b, t = state
    for v, km, mins in g.edges.get(node, []):
        used = drive_cost(km, mins, t, Tfun)
        step = up(mins)
        if b - used >= RESERVE and t + step - t0 <= HORIZON_MIN:
            yield ("drive", v), (v, b - used, t + step), step
    if node in g.chargers:
        for target in CHARGE_TARGETS:
            if target > b:
                dt = up(charge_time(b, target, t, Tfun))
                if t + dt - t0 <= HORIZON_MIN:
                    yield ("charge", target), (node, target, t + dt), dt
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
      "fifo": everywhere. This is the classic "arriving earlier is never
             worse" assumption; used for baseline P2. Can miss plans in heat.
      False : no pruning.
    """
    if dominance is None:
        dominance = "safe" if allow_wait else False
    s0 = (start, b0, t0)
    pq = [(h(start, b0), 0, s0)]
    parent = {s0: None}
    closed = set()
    best_t = {}               # (node, battery) -> earliest expanded time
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
                best_t.get((node, bb), math.inf) <= t for bb in range(b, 101)):
            pruned += 1
            continue
        closed.add(s)
        if prune_here:
            best_t[(node, b)] = min(t, best_t.get((node, b), math.inf))
        expansions += 1
        if node == goal and b >= RESERVE:
            plan = []
            while parent[s] is not None:
                prev, action = parent[s]
                plan.append(action)
                s = prev
            return {"cost": gcost, "plan": plan[::-1], "expansions": expansions,
                    "violations": violations, "pruned": pruned}
        for action, s2, step in successors(g, s, Tfun, allow_wait, t0):
            if check_consistency and h(node, b) > step + h(s2[0], s2[1]) + 1e-9:
                violations += 1
            if s2 in closed:
                continue
            g2 = gcost + step
            if s2 not in parent:
                parent[s2] = (s, action)
                heapq.heappush(pq, (g2 + h(s2[0], s2[1]), g2, s2))
            elif action[0] == "wait" and parent[s2][1][0] != "wait":
                # same state (so same cost) also reachable by waiting:
                # mark it as wait-reached so it is not pruned
                parent[s2] = (s, action)
                heapq.heappush(pq, (g2 + h(s2[0], s2[1]), g2, s2))
    return {"cost": None, "plan": None, "expansions": expansions,
            "violations": violations, "pruned": pruned}


# ------------------------------------------------------------ simulation
def simulate(g, plan, start, b0, t0, Tfun):
    """Replay a plan under the real temperatures.
    stranded: battery below 0 %;  unsafe: battery below the reserve."""
    node, b, t = start, b0, t0
    lowest = b0
    for kind, arg in plan:
        if kind == "drive":
            km, mins = next((k, m) for v, k, m in g.edges[node] if v == arg)
            b -= drive_cost(km, mins, t, Tfun)
            t += up(mins)
            node = arg
            lowest = min(lowest, b)
            if b < 0:
                return {"ok": False, "safe": False, "time": t - t0,
                        "stranded_at": node, "lowest": lowest}
        elif kind == "charge":
            if arg > b:
                t += up(charge_time(b, arg, t, Tfun))
                b = arg
        elif kind == "wait":
            t += arg
    return {"ok": True, "safe": lowest >= RESERVE, "time": t - t0,
            "final_battery": b, "lowest": lowest}
