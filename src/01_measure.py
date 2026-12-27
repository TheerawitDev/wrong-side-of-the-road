"""How far is it from each bus stop to the point straight across the road?"""
import heapq, json, math, sys
from collections import Counter, defaultdict
from network import *
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf8")

segs, foot = build()
G = Grid(segs)
cross_nodes = {n["id"] for n in load("crossings.json")}
signals = [xy(n["lat"], n["lon"]) for n in load("signals.json")]
where = {}
for s in segs: where[s[2]], where[s[3]] = s[0], s[1]

# --- places to cross, as (segment, position along it, kind)
places = []
F = Grid(foot)
sig = Grid([(p, p) for p in signals])
# a BTS or MRT station lets people cross through its concourse
stations = [xy(n["lat"], n["lon"]) for n in load("stations.json")]
sta = Grid([(p, p) for p in stations])
for i, (a, b, na, nb, name, one, ln, up) in enumerate(segs):
    L = math.dist(a, b)
    if up or L == 0: continue
    if na in cross_nodes: places.append((i, 0.0, "crossing"))
    if nb in cross_nodes: places.append((i, 1.0, "crossing"))
    mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    for j in F.near(mid, L / 2 + 5):                    # footbridges, underpasses and footways that cross the carriageway
        t = meet(a, b, *foot[j])
        if t is not None: places.append((i, min(1, max(0, t)), "footway"))
    for j in sig.near(mid, L / 2 + 30):                 # generous: any traffic light on or beside the road counts
        t, d = project(signals[j], a, b)
        if d < 30: places.append((i, t, "signal"))
    for j in sta.near(mid, L / 2 + 60):
        t, d = project(stations[j], a, b)
        if d < 60: places.append((i, t, "station"))

# --- one graph per road name; walking follows the road
adj = defaultdict(list)
for i, (a, b, na, nb, name, *_ ) in enumerate(segs):
    L = math.dist(a, b); adj[name, na].append(((name, nb), L)); adj[name, nb].append(((name, na), L))
# join the two carriageways of a road where their ends are close, so a gap in the map does not cut the walk
ends = defaultdict(list)
for k in adj:
    if len(adj[k]) == 1: ends[k[0]].append(k)
for name, E in ends.items():
    for i, p in enumerate(E):
        for q in E[i + 1:]:
            d = math.dist(where[p[1]], where[q[1]])
            if d < 60: adj[p].append((q, d)); adj[q].append((p, d))

def spread(src):
    dist, h = {}, []
    for k, d in src:
        if d < dist.get(k, 1e9): dist[k] = d; heapq.heappush(h, (d, k))
    while h:
        d, k = heapq.heappop(h)
        if d > dist[k]: continue
        for q, w in adj[k]:
            if d + w < dist.get(q, 1e9): dist[q] = d + w; heapq.heappush(h, (d + w, q))
    return dist

def reach(kinds):
    src, on = [], defaultdict(list)
    for i, t, k in places:
        if k in kinds:
            a, b, na, nb, name = segs[i][:5]; L = math.dist(a, b)
            src += [((name, na), t * L), ((name, nb), (1 - t) * L)]; on[i].append(t)
    return spread(src), on

def to_nearest(i, t, D, on):
    a, b, na, nb, name = segs[i][:5]; L = math.dist(a, b)
    return min([D.get((name, na), 1e9) + t * L, D.get((name, nb), 1e9) + (1 - t) * L] + [abs(t - u) * L for u in on.get(i, [])])

def two_way(i, t):
    """Is there a carriageway of the same road going the other way? Returns the width to walk across, or None."""
    a, b, na, nb, name, one, ln, up = segs[i]; p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]))
    if not one: return 3.25 * ln if ln >= 4 else None
    best = None
    for j in G.near(p, 45):
        c = segs[j]
        if c[4] != name or not c[5]: continue
        dot = ((b[0] - a[0]) * (c[1][0] - c[0][0]) + (b[1] - a[1]) * (c[1][1] - c[0][1])) / (math.dist(a, b) * math.dist(c[0], c[1]) + 1e-9)
        d = project(p, c[0], c[1])[1]
        if dot < -0.8 and 4 < d < 45: best = min(best or 99, d)
    return None if best is None else best + 3.25 * max(ln, 2)

A, onA = reach({"crossing", "footway", "station", "signal"}); M, onM = reach({"crossing", "footway", "station"})
stops, why = [], Counter()
for n in load("stops.json"):
    if n["tags"].get("highway") != "bus_stop": continue
    p = xy(n["lat"], n["lon"]); c = [(project(p, segs[i][0], segs[i][1]), i) for i in G.near(p, 30) if not segs[i][7]]
    c = [(d, t, i) for (t, d), i in c if d < 30]
    if not c: why["not beside a main road"] += 1; continue
    d, t, i = min(c); w = two_way(i, t)
    if w is None: why["one-way or under four lanes"] += 1; continue
    near, mapped = to_nearest(i, t, A, onA), to_nearest(i, t, M, onM)
    if near > 5000: why["no place to cross found on this road inside the study area"] += 1; continue
    a, b = segs[i][:2]; q = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])); la, lo = latlon(q)
    stops.append(dict(id=n["id"], name=n["tags"].get("name:en") or n["tags"].get("name") or "", road=segs[i][4], seg=i, t=t, lat=round(la, 6), lon=round(lo, 6),
                      width=round(w, 1), near=round(near, 1), detour=round(2 * near + w, 1), detour_mapped=round(2 * min(mapped, 5000) + w, 1)))
    why["used"] += 1
v = np.array([s["detour"] for s in stops]); m = np.array([s["detour_mapped"] for s in stops])
out = dict(stops=len(stops), median=float(np.median(v)), over200=int((v > 200).sum()), over400=int((v > 400).sum()), over400_mapped=int((m > 400).sum()), median_mapped=float(np.median(m)), sorted_out=dict(why))
(ROOT / "outputs/measure.json").write_text(json.dumps(out, indent=1)); (ROOT / "data/stops.json").write_text(json.dumps(stops, ensure_ascii=False), encoding="utf8")
(ROOT / "raw/places.json").write_text(json.dumps(places))
if __name__ == "__main__":
    print(json.dumps(out, indent=1)); print(Counter(k for *_, k in places))
    for s in sorted(stops, key=lambda s: -s["detour"])[:30]: print(round(s["detour"]), round(s["detour_mapped"]), s["road"], "|", s["name"], s["lat"], s["lon"])
