"""Bangkok's wide two-way roads, the places to cross them, and the bus stops beside them (OpenStreetMap)."""
import json, math, pathlib
from collections import defaultdict
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
LAT0, LON0 = 13.75, 100.5425
KX, KY = 111320 * math.cos(math.radians(LAT0)), 110574
BIG = {"primary", "secondary", "trunk"}
FOOT = {"footway", "path", "steps", "pedestrian", "corridor", "elevator"}
xy = lambda lat, lon: ((lon - LON0) * KX, (lat - LAT0) * KY)
latlon = lambda p: (LAT0 + p[1] / KY, LON0 + p[0] / KX)
load = lambda f: json.loads((ROOT / "raw" / f).read_text(encoding="utf8"))["elements"]


def lanes(t):
    try: return int(t.get("lanes", "0").split(";")[0])
    except ValueError: return 0


class Grid:
    """Segments in square cells, for fast nearest and crossing searches."""
    def __init__(self, segs, size=60):
        self.s, self.z, self.c = segs, size, defaultdict(list)
        for i, (a, b, *_) in enumerate(segs):
            for cx in range(int(min(a[0], b[0]) // size), int(max(a[0], b[0]) // size) + 1):
                for cy in range(int(min(a[1], b[1]) // size), int(max(a[1], b[1]) // size) + 1):
                    self.c[cx, cy].append(i)

    def near(self, p, r):
        z, out = self.z, set()
        for cx in range(int((p[0] - r) // z), int((p[0] + r) // z) + 1):
            for cy in range(int((p[1] - r) // z), int((p[1] + r) // z) + 1):
                out.update(self.c.get((cx, cy), ()))
        return out


def project(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return t, math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def meet(a, b, c, d):
    r, s = (b[0] - a[0], b[1] - a[1]), (d[0] - c[0], d[1] - c[1]); k = r[0] * s[1] - r[1] * s[0]
    if abs(k) < 1e-9: return None
    t = ((c[0] - a[0]) * s[1] - (c[1] - a[1]) * s[0]) / k; u = ((c[0] - a[0]) * r[1] - (c[1] - a[1]) * r[0]) / k
    return t if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9 else None


def build():
    ways = load("roads.json")
    segs, foot = [], []          # road segment: a, b, node a, node b, name, one-way, lanes
    for w in ways:
        t = w["tags"]; h = t.get("highway"); g = [xy(q["lat"], q["lon"]) for q in w["geometry"]]
        if h in BIG and (t.get("name:en") or t.get("name")):
            up = t.get("bridge", "no") != "no" or t.get("tunnel", "no") != "no"
            one = t.get("oneway") in ("yes", "-1")
            for i in range(len(g) - 1):
                segs.append((g[i], g[i + 1], w["nodes"][i], w["nodes"][i + 1], t.get("name:en") or t["name"], one, lanes(t), up))
        elif h in FOOT:
            foot += [(g[i], g[i + 1]) for i in range(len(g) - 1)]
    return segs, foot
