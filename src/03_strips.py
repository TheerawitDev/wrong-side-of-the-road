"""Straightened satellite strips of the road around each proposed site, to look for crossings the map has missed.
Sites already read are skipped. Usage: python src/03_strips.py <output folder> <first> <last> [metres each way]
With "plan" as a fifth argument it draws a close second look at the sites of the twenty-crossing plan not yet read twice."""
import io, importlib, json, math, sys, time, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import map_coordinates
from network import *
m = importlib.import_module("01_measure"); segs, G = m.segs, m.G
out = pathlib.Path(sys.argv[1]); a0, b0 = int(sys.argv[2]), int(sys.argv[3]); REACH = float(sys.argv[4]) if len(sys.argv) > 4 else 400
sites = json.loads((ROOT / "outputs/place.json").read_text(encoding="utf8"))["sites"][a0:b0]
again = sys.argv[5:] == ["plan"]
if again: sites = [dict(c, rank=k + 1) for k, c in enumerate(json.loads((ROOT / "outputs/plan.json").read_text(encoding="utf8"))["plans"]["20"]["sites"]) if c["status"] != "read twice"][a0:b0]
else: sites = [c for c in sites if c["status"] == "not checked"]
touch = defaultdict(list)
for i, s in enumerate(segs): touch[s[2]].append(i); touch[s[3]].append(i)


def trace(c):
    p = xy(c["lat"], c["lon"])
    i = min((i for i in G.near(p, 60) if segs[i][4] == c["road"] and not segs[i][7]), key=lambda i: project(p, segs[i][0], segs[i][1])[1])
    arms = []
    for end in (0, 1):
        pts, node, cur, L = [p], segs[i][2 + end], i, 0
        while L < REACH:
            q = segs[cur][0] if segs[cur][2] == node else segs[cur][1]
            L += math.dist(pts[-1], q); d = (q[0] - pts[-1][0], q[1] - pts[-1][1]); pts.append(q)
            best = None
            for j in touch[node]:
                if j == cur or segs[j][4] != c["road"]: continue
                n2 = segs[j][3] if segs[j][2] == node else segs[j][2]; r = segs[j][1] if segs[j][2] == node else segs[j][0]
                e = (r[0] - q[0], r[1] - q[1]); cos = (d[0] * e[0] + d[1] * e[1]) / (math.hypot(*d) * math.hypot(*e) + 1e-9)
                if cos > .3 and (best is None or cos > best[0]): best = (cos, j, n2)
            if best is None: break
            _, cur, node = best
        arms.append(pts)
    line = np.array(arms[0][::-1] + arms[1][1:]); L0 = sum(math.dist(u, v) for u, v in zip(arms[0], arms[0][1:]))
    return line, L0

PX, HALF, paths = (.125 if again else .25), 32, {}
def strip(c):
    line, L0 = trace(c); keep = np.r_[True, np.hypot(*np.diff(line, axis=0).T) > .01]; line = line[keep]
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]; u = np.arange(max(0, L0 - REACH), min(s[-1], L0 + REACH), PX)
    X, Y = np.interp(u, s, line[:, 0]), np.interp(u, s, line[:, 1]); w = 24
    dx, dy = np.gradient(np.convolve(np.pad(X, w, "edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid")), np.gradient(np.convolve(np.pad(Y, w, "edge"), np.ones(2 * w + 1) / (2 * w + 1), "valid")); n = np.hypot(dx, dy); nx, ny = -dy / n, dx / n
    paths[c["rank"]] = [latlon(q) for q in zip(X[::round(1 / PX)], Y[::round(1 / PX)])]          # one point per metre
    v = np.arange(HALF, -HALF, -PX)[:, None]; PXs, PYs = X + v * nx, Y + v * ny
    x0, x1, y0, y1 = PXs.min() - 5, PXs.max() + 5, PYs.min() - 5, PYs.max() + 5
    def merc(p): la, lo = latlon(p); return lo * 20037508.34 / 180, math.log(math.tan((90 + la) * math.pi / 360)) / math.pi * 20037508.34
    (ax, ay), (bx, by) = merc((x0, y0)), merc((x1, y1)); q = .28 if again else PX; W = min(4000, int((x1 - x0) / q)); H = min(4000, int((y1 - y0) / q))
    for tries in range(6):                                      # the image server refuses some large requests: ask again, a little coarser
        f = .85 ** tries
        url = f"https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/export?bbox={ax},{ay},{bx},{by}&bboxSR=3857&imageSR=3857&size={int(W * f)},{int(H * f)}&format=jpg&f=image"
        try: im = np.asarray(Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "urban-crossing-study/1.0"}), timeout=40).read())).convert("RGB"), float); break
        except Exception as e:
            if tries == 5: print(c["rank"], "no image:", e); return None
            time.sleep(1)
    r, k = (y1 - PYs) / (y1 - y0) * (im.shape[0] - 1), (PXs - x0) / (x1 - x0) * (im.shape[1] - 1)
    a = np.stack([map_coordinates(im[..., q], [r, k], order=1) for q in range(3)], -1).clip(0, 255)
    a = 255 * (a / 255) ** .75                                  # lift the shadows
    return a.astype("uint8"), L0 - u[0]

F = ImageFont.truetype("arial.ttf", 20)
with ThreadPoolExecutor(4) as P: got = list(P.map(strip, sites))
for c, g in zip(sites, got):
    if g is None: continue
    a, mid = g
    half = a.shape[1] // 2 + 1; rows = [a[:, :half], a[:, half:]]; W = max(r.shape[1] for r in rows)
    im = Image.new("RGB", (W, 2 * a.shape[0] + 62), "black"); d = ImageDraw.Draw(im); d.text((6, 4), f"{c['rank']}  {c['road']}   site at {mid:.0f} m", fill="white", font=F)
    for r, row in enumerate(rows):
        y = 28 + r * (a.shape[0] + 18); im.paste(Image.fromarray(row), (0, y))
        for x in range(0, row.shape[1]):
            g = (r * half + x) * PX
            if abs(g % 50) < PX / 2: d.text((x, y + a.shape[0] - 2), f"{g:.0f}", fill="yellow", font=ImageFont.truetype("arial.ttf", 15)); d.line((x, y, x, y + 7), fill="yellow")
        x = mid / PX - r * half
        if 0 <= x < row.shape[1]: d.polygon([(x - 8, y), (x + 8, y), (x, y + 14)], fill="red")
    im.save(out / f"strip_{c['rank']:02d}.jpg", quality=90)
(ROOT / ("raw/paths_plan.json" if again else "raw/paths.json")).write_text(json.dumps(dict(paths=paths, mid={c["rank"]: g[1] for c, g in zip(sites, got) if g}, road={c["rank"]: c["road"] for c in sites})), encoding="utf8")
print("strips:", [c["rank"] for c in sites])
