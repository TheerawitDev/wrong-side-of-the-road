"""Pack the results into one web page. Usage: python src/06_web.py"""
import contextlib, csv, importlib, io
from concurrent.futures import ThreadPoolExecutor
with contextlib.redirect_stdout(io.StringIO()): P = importlib.import_module("05_plan")
from network import *
g, m = P.g, P.g.m
plan = json.loads((ROOT / "outputs/plan.json").read_text(encoding="utf8")); R = lambda p: [round(p[0]), round(p[1])]
x0, y0 = xy(13.700, 100.485); x1, y1 = xy(13.800, 100.600); inside = lambda p, e=700: x0 - e < p[0] < x1 + e and y0 - e < p[1] < y1 + e


def lines(ways, tol=2):
    out = []
    for w in ways:
        q = [xy(a["lat"], a["lon"]) for a in w["geometry"]]
        if not any(inside(p) for p in q): continue
        keep = [q[0]] + [b for a, b, c in zip(q, q[1:], q[2:]) if abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) > tol * math.dist(a, c)] + [q[-1]]
        out.append([v for p in keep for v in R(p)])
    return out


roads = lines(w for w in load("roads.json") if w["tags"].get("highway") in BIG)
river = lines(w for w in load("river.json") if w["tags"].get("name:en") == "Chao Phraya River")
cross, seen = [], set()
for i, t, k in m.places:
    a, b = g.segs[i][:2]; p = (a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])); c = (round(p[0] / 25), round(p[1] / 25))
    if inside(p, 0) and c not in seen: seen.add(c); cross.append(R(p))
ok = [c for c in g.reach_ if P.state[c] != "unclear"]
with ThreadPoolExecutor(3) as T: best = [0] + [round(v) for _, v, _ in T.map(lambda k: P.best(k, ok), range(1, 11))]
S = {tuple(round(v, 6) for v in latlon(g.cands[c][0])): c for c in g.reach_}; sites = plan["plans"]["10"]["sites"]; left = [S[s["lat"], s["lon"]] for s in sites]; now = g.start[:]; order = []
while left:
    c = max(left, key=lambda c: sum(max(0, now[j] - d) for j, d in g.reach_[c])); left.remove(c); order.append(c)
    for j, d in g.reach_[c]: now[j] = min(now[j], d)
idx = {c: i for i, c in enumerate(g.reach_)}
data = dict(roads=roads, river=river, cross=cross, stops=[R(xy(s["lat"], s["lon"])) + [s["name"], s["road"], round(s["width"]), round(s["near"]), round(n)] for s, n in zip(m.stops, g.start)],
            cands=[R(g.cands[c][0]) + [int(P.state[c] == "unclear"), [v for j, d in g.reach_[c] for v in (j, round(d))]] for c in g.reach_], plan=[idx[c] for c in order], roadof=[g.cands[c][1] for c in order],
            found=[R(xy(q["lat"], q["lon"])) + [q["kind"][0]] for q in plan["missing"]], look=[R(xy(q["lat"], q["lon"])) + [q["road"], q["saves"]] for q in plan["look_first"]], best=best, box=[round(v) for v in (x0, y0, x1, y1)], origin=[LAT0, LON0, KX, KY])
s = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
(ROOT / "web/wrong_side_of_the_road.html").write_text((ROOT / "web/template.html").read_text(encoding="utf8").replace("/*DATA*/null", s), encoding="utf8")
with open(ROOT / "outputs/ten_crossings.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["order", "road", "lat", "lon", "stops helped", "metres saved", "walks before (m)", "walks after (m)"])
    for n, c in enumerate(order, 1):
        q = next(q for q in sites if (q["lat"], q["lon"]) == tuple(round(v, 6) for v in latlon(g.cands[c][0]))); w.writerow([n, q["road"], q["lat"], q["lon"], len(q["stops"]), q["saves"], " / ".join(str(a["before"]) for a in q["stops"]), " / ".join(str(a["after"]) for a in q["stops"])])
with open(ROOT / "outputs/missing_from_map.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["road", "kind", "lat", "lon"]); [w.writerow([q["road"], q["kind"], q["lat"], q["lon"]]) for q in plan["missing"]]
h = [a for q in sites for a in q["stops"]]; print(len(s) // 1024, "KB", "best", best, "helped", len(h), "mean before", sum(a["before"] for a in h) / len(h), "after", sum(a["after"] for a in h) / len(h))
