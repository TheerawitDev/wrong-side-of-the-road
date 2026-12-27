"""Choose where new crossings save bus riders the most walking. Greedy choice, with a proof of how far from the best it can be.
Usage: python src/02_place.py [number of crossings]"""
import json, math, sys, importlib
from collections import defaultdict
from network import *
m = importlib.import_module("01_measure")
segs, G, adj = m.segs, m.G, m.adj
K, STEP = int(sys.argv[1]) if len(sys.argv) > 1 else 40, 20
# what was seen on the satellite strips (src/03_strips.py, src/04_record.py)
chk = ROOT / "data/checked.json"
read = json.loads(chk.read_text(encoding="utf8")) if chk.exists() else []
known = [(xy(q["lat"], q["lon"]), c["road"]) for c in read for q in c["found"]]
def status(p, name):
    """Has the stretch around this point been read? Strips reach 300 m each way; a clear one counts for its middle 200 m, an unreadable one for all of it."""
    near_ = sorted((round(math.dist(p, xy(c["lat"], c["lon"])) / 20), -c["round"], c["status"], c.get("close", False)) for c in read if c["road"] == name)
    if near_ and near_[0][0] <= 15 and near_[0][2] == "unclear": return "unclear"
    if any(d <= 5 and close and st != "unclear" for d, _, st, close in near_): return "read twice"
    return "read" if near_ and near_[0][0] <= 10 else "not checked"


def span(p, name):
    """The same point on every carriageway of the road."""
    return [(i, project(p, segs[i][0], segs[i][1])[0]) for i in G.near(p, 45) if segs[i][4] == name and not segs[i][7] and project(p, segs[i][0], segs[i][1])[1] < 45]

cands = []
for i, (a, b, na, nb, name, one, ln, up) in enumerate(segs):
    if up: continue
    L = math.dist(a, b); n = max(1, round(L / STEP))
    for k in range(n):
        t = (k + .5) / n; cands.append(((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])), name))
byname = defaultdict(list)
for c, (p, name) in enumerate(cands): byname[name].append(c)
spans = {}

def from_stop(s):
    a, b, na, nb, name = segs[s["seg"]][:5]; L = math.dist(a, b)
    D = m.spread([((name, na), s["t"] * L), ((name, nb), (1 - s["t"]) * L)])
    def dist(sp):
        best = 1e9
        for i, t in sp:
            c = segs[i]; l = math.dist(c[0], c[1])
            best = min(best, D.get((name, c[2]), 1e9) + t * l, D.get((name, c[3]), 1e9) + (1 - t) * l, abs(t - s["t"]) * L if i == s["seg"] else 1e9)
        return best
    return dist

near, reach_ = [], defaultdict(list)          # candidate -> [(stop, distance)]
for k, s in enumerate(m.stops):
    q = xy(s["lat"], s["lon"]); dist = from_stop(s); now = s["near"]
    for p, road in known:
        if road == s["road"] and math.dist(p, q) < now: now = min(now, dist(span(p, road)))
    near.append(now)
    for c in byname[s["road"]]:
        if math.dist(cands[c][0], q) < now:
            if c not in spans: spans[c] = span(*cands[c])
            d = dist(spans[c])
            if d < now: reach_[c].append((k, d))
start = near[:]; width = [s["width"] for s in m.stops]
gain = lambda c: sum(2 * max(0, near[k] - d) for k, d in reach_[c])
total0 = sum(2 * n for n in start); chosen, curve, bound = [], [0], []
for r in range(K):
    g = sorted(((gain(c), -c) for c in reach_), reverse=True)
    if r == 0: g0 = g
    c = -g[0][1]; saved = g[0][0]
    helped = [k for k, d in reach_[c] if near[k] - d > 25]
    la, lo = latlon(cands[c][0])
    chosen.append(dict(rank=r + 1, road=cands[c][1], lat=round(la, 6), lon=round(lo, 6), saves=round(saved), stops=len(helped), status=status(*cands[c]), names=[m.stops[k]["name"] for k in helped if m.stops[k]["name"]]))
    for k, d in reach_[c]: near[k] = min(near[k], d)
    curve.append(curve[-1] + saved)
# upper bound: with diminishing returns, the best K sites save at most  S + (sum of the K largest gains still available), for any set already chosen
def ceiling(k):
    now = start[:]; done, best = 0, 1e18
    for r in range(k + 1):
        g = sorted((sum(2 * max(0, now[j] - d) for j, d in reach_[c]) for c in reach_), reverse=True)
        best = min(best, done + sum(g[:k]))
        if r < k:
            c = next(c for c in reach_ if cands[c][1] == chosen[r]["road"] and tuple(round(v, 6) for v in latlon(cands[c][0])) == (chosen[r]["lat"], chosen[r]["lon"]))
            for j, d in reach_[c]: now[j] = min(now[j], d)
            done = curve[r + 1]
    return best
det = lambda N: [2 * n + w for n, w in zip(N, width)]
over = lambda N: sum(d > 400 for d in det(N))
res = dict(stops=len(start), mean_before=sum(det(start)) / len(start), over400_before=over(start), total_before=total0, sites=chosen, curve=curve, over400_after=over(near), proven={str(k): curve[k] / ceiling(k) for k in (10, 20) if k <= K})
n10 = start[:]
for r in range(10):
    c = next(c for c in reach_ if (chosen[r]["lat"], chosen[r]["lon"]) == tuple(round(v, 6) for v in latlon(cands[c][0])))
    for j, d in reach_[c]: n10[j] = min(n10[j], d)
res["over400_after10"] = over(n10); res["mean_after10"] = sum(det(n10)) / len(n10)
(ROOT / "outputs/place.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf8")
(ROOT / "raw/start.json").write_text(json.dumps(start))
print({k: v for k, v in res.items() if k not in ("sites", "curve")}); print([round(100 * c / total0) for c in curve])
for c in chosen[:24]: print(c["rank"], c["road"], c["lat"], c["lon"], c["saves"], c["stops"], c["status"], c["names"][:2])
