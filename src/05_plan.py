"""The best set of new crossings, solved exactly (integer programme), using only stretches whose satellite strip could be read.
Usage: python src/05_plan.py"""
import contextlib, importlib, io, time
from collections import Counter
import scipy.sparse as sp
from scipy.optimize import milp, LinearConstraint, Bounds
with contextlib.redirect_stdout(io.StringIO()): g = importlib.import_module("02_place")
from network import *
start, reach_, cands, stops, width = g.start, g.reach_, g.cands, g.m.stops, g.width
state = {c: g.status(*cands[c]) for c in reach_}


def best(k, allowed):
    """Most metres saved by k crossings: y = crossing built, x = stop uses that crossing (at most one)."""
    C = [c for c in allowed if reach_[c]]; ix = {c: i for i, c in enumerate(C)}
    pairs = [(j, ix[c], 2 * (start[j] - d)) for c in C for j, d in reach_[c] if start[j] - d > 1]
    n, m = len(C), len(pairs); val = np.array([p[2] for p in pairs]); J = {j: i for i, j in enumerate(sorted({p[0] for p in pairs}))}
    r = np.arange(m)
    one = sp.csr_matrix((np.ones(m), ([J[p[0]] for p in pairs], n + r)), (len(J), n + m))
    use = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[r, r], np.r_[n + r, [p[1] for p in pairs]])), (m, n + m))
    num = sp.csr_matrix((np.ones(n), (np.zeros(n, int), np.arange(n))), (1, n + m))
    res = milp(np.r_[np.zeros(n), -val], constraints=[LinearConstraint(one, ub=1), LinearConstraint(use, ub=0), LinearConstraint(num, ub=k)],
               bounds=Bounds(0, 1), integrality=np.r_[np.ones(n), np.zeros(m)], options=dict(time_limit=50, mip_rel_gap=1e-6))
    return [C[i] for i in range(n) if res.x[i] > .5], -res.fun, res.mip_gap


def after(S):
    now = start[:]
    for c in S:
        for j, d in reach_[c]: now[j] = min(now[j], d)
    return now


if __name__ == "__main__":
    ok = [c for c in reach_ if state[c] != "unclear"]; out = dict(stops=len(start), plans={})
    det = lambda N: np.array([2 * a + w for a, w in zip(N, width)])
    base = det(start); out["before"] = dict(mean=base.mean(), median=float(np.median(base)), over200=int((base > 200).sum()), over400=int((base > 400).sum()))
    for k in (5, 10, 20):
        t = time.time(); S, v, gap = best(k, ok); N = after(S); D = det(N); left = set(S); rows = []
        for c in sorted(S, key=lambda c: -(v - sum(2 * (a - b) for a, b in zip(start, after(left - {c}))))):
            users = [(j, d) for j, d in reach_[c] if abs(d - N[j]) < 1e-9 and start[j] - d > 25]; la, lo = latlon(cands[c][0])
            rows.append(dict(road=cands[c][1], lat=round(la, 6), lon=round(lo, 6), status=state[c], saves=round(sum(2 * (start[j] - d) for j, d in users)),
                             stops=[dict(name=stops[j]["name"], before=round(base[j]), after=round(D[j])) for j, d in users]))
        greedy = 0; now = start[:]
        for _ in range(k):
            c = max(ok, key=lambda c: sum(max(0, now[j] - d) for j, d in reach_[c]))
            for j, d in reach_[c]: now[j] = min(now[j], d)
        greedy = sum(2 * (a - b) for a, b in zip(start, now))
        out["plans"][k] = dict(saved=v, gap=gap, greedy=greedy, mean=D.mean(), over200=int((D > 200).sum()), over400=int((D > 400).sum()), sites=rows)
        print(k, "saved", round(v), "greedy", round(greedy), "gap", gap, "over400", out["plans"][k]["over400"], "over200", out["plans"][k]["over200"], "mean", round(D.mean()), Counter(r["status"] for r in rows), round(time.time() - t, 1), "s")
        if k != 5:
            for r in rows: print("  ", r["status"], r["road"], r["lat"], r["lon"], r["saves"], [(s["name"][:22], s["before"], s["after"]) for s in r["stops"]])
    # stretches the strips could not settle: where someone should look first
    un = [c for c in reach_ if state[c] == "unclear"]; S, v, _ = best(10, un)
    out["look_first"] = [dict(road=cands[c][1], lat=round(latlon(cands[c][0])[0], 6), lon=round(latlon(cands[c][0])[1], 6), saves=round(sum(2 * (start[j] - d) for j, d in reach_[c]))) for c in S]
    # how often was the map wrong?
    P = Grid([(lambda a, b, t: ((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])),) * 2)(*g.segs[i][:2], t) for i, t, _ in g.m.places])
    far = lambda p: min([math.dist(p, P.s[j][0]) for j in P.near(p, 60)], default=99) > 35
    new = [(r, q) for r in g.read for q in r["found"] if far(xy(q["lat"], q["lon"]))]
    keep = []                                     # the same crossing can be seen on two overlapping strips
    for r, q in new:
        if all(math.dist(xy(q["lat"], q["lon"]), xy(o["lat"], o["lon"])) > 30 for o in keep): keep.append(dict(q, road=r["road"]))
    out["missing"] = keep
    out["check"] = dict(strips=len(g.read), unclear=sum(r["status"] == "unclear" for r in g.read), missing=len(keep), with_missing=len({(r["round"], r["rank"]) for r, _ in new}), kinds=dict(Counter(q["kind"] for q in keep)),
                        close=len({(r["round"], r["rank"]) for r, q in new if math.dist(xy(r["lat"], r["lon"]), xy(q["lat"], q["lon"])) < 150}))
    b0 = np.array([s["detour"] for s in stops]); out["map_only"] = dict(mean=b0.mean(), over400=int((b0 > 400).sum()), over200=int((b0 > 200).sum()))
    print(out["before"], out["map_only"], out["check"]); print(out["look_first"])
    (ROOT / "outputs/plan.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf8")
