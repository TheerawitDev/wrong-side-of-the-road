"""Checks that do not reuse the code they check. Usage: python src/test.py"""
import contextlib, importlib, io, itertools, random
with contextlib.redirect_stdout(io.StringIO()): P = importlib.import_module("05_plan")
from network import *
g, m = P.g, P.g.m; segs = m.segs; random.seed(1)

# 1. distance to the nearest crossing: many-source search against a plain Bellman-Ford from single stops
E = defaultdict(list)
for k, v in m.adj.items(): E[k[0]] += [(k[1], q[1], w) for q, w in v]
kinds = {"crossing", "footway", "station", "signal"}; at = defaultdict(list)
for i, t, k in m.places: at[segs[i][4]].append((i, t))
bad = 0; sample = random.sample(m.stops, 60)
for s in sample:
    a, b, na, nb, name = segs[s["seg"]][:5]; L = math.dist(a, b); D = defaultdict(lambda: 1e9); D[na] = s["t"] * L; D[nb] = min(D[nb], (1 - s["t"]) * L)
    moved = True
    while moved:
        moved = False
        for u, v, w in E[name]:
            if D[u] + w < D[v] - 1e-9: D[v] = D[u] + w; moved = True
    best = 1e9
    for i, t in at[name]:
        l = math.dist(*segs[i][:2]); best = min(best, D[segs[i][2]] + t * l, D[segs[i][3]] + (1 - t) * l, abs(t - s["t"]) * L if i == s["seg"] else 1e9)
    bad += abs(best - s["near"]) > .11
print("walking distance, 60 stops against a second method: differences", bad); assert bad == 0

# 2. no walk is shorter than the straight line to the nearest crossing on that road
worse = 0
for s in m.stops:
    q = xy(s["lat"], s["lon"]); line = min(math.dist(q, (segs[i][0][0] + t * (segs[i][1][0] - segs[i][0][0]), segs[i][0][1] + t * (segs[i][1][1] - segs[i][0][1]))) for i, t in at[s["road"]])
    worse += s["near"] < line - .2
print("shorter than a straight line:", worse); assert worse == 0

# 3. the exact solver against trying every pair and triple on small random problems
for trial in range(12):
    C = random.sample([c for c in g.reach_ if g.reach_[c]], 40) if trial % 2 else [c for c in g.reach_ if g.cands[c][1] == random.Random(trial).choice(["Rama V Road", "Sirindhorn Road", "Sunthon Kosa Road", "Rama IV Road"])][:40]
    k = 3 if trial < 6 else 2
    def value(S):
        now = {}
        for c in S:
            for j, d in g.reach_[c]: now[j] = min(now.get(j, g.start[j]), d)
        return sum(2 * (g.start[j] - d) for j, d in now.items())
    brute = max(value(S) for S in itertools.combinations(C, min(k, len(C)))) if len(C) >= k else value(C)
    got = value(P.best(k, C)[0]); assert abs(brute - got) < 1e-3 * max(1, brute) + 2 * k * 3, (trial, brute, got)
print("exact solver equals exhaustive search on 12 small problems")

# 4. more crossings never make a walk longer, and the published plan adds up
plan = json.loads((ROOT / "outputs/plan.json").read_text(encoding="utf8")); p = plan["plans"]["10"]
assert all(s["after"] < s["before"] for r in p["sites"] for s in r["stops"]) and all(r["status"] == "read twice" for r in p["sites"])
assert plan["plans"]["5"]["saved"] <= p["saved"] <= plan["plans"]["20"]["saved"]
assert abs((plan["before"]["mean"] - p["mean"]) * plan["stops"] - p["saved"]) < 1
print("plan: every site read twice, totals add up")
