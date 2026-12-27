"""Figures for the README and the project page. Usage: python src/07_figures.py"""
import contextlib, importlib, io
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
with contextlib.redirect_stdout(io.StringIO()): P = importlib.import_module("05_plan")
from network import *
g, m = P.g, P.g.m; plan = json.loads((ROOT / "outputs/plan.json").read_text(encoding="utf8")); sites = plan["plans"]["10"]["sites"]
plt.rcParams.update({"font.family": ["Segoe UI", "Leelawadee UI", "DejaVu Sans"], "text.color": "#22252b", "axes.edgecolor": "#d8dade"})
C = ["#f2cf9f", "#e79a4c", "#c9541c", "#7d1d0c"]; BG = "#f3f2ee"; BLUE = "#1b5fa8"
x0, y0 = xy(13.700, 100.485); x1, y1 = xy(13.800, 100.600)
roads = [[xy(a["lat"], a["lon"]) for a in w["geometry"]] for w in load("roads.json") if w["tags"].get("highway") in BIG]
river = [[xy(a["lat"], a["lon"]) for a in w["geometry"]] for w in load("river.json") if w["tags"].get("name:en") == "Chao Phraya River"]
now = P.after([c for c in g.reach_ if tuple(round(v, 6) for v in latlon(g.cands[c][0])) in {(s["lat"], s["lon"]) for s in sites}])


def draw(ax, near, extra=None, size=1.0):
    ax.set_facecolor(BG)
    for r in river: ax.plot(*zip(*r), color="#cfdfe8", lw=7 * size, solid_capstyle="round", zorder=1)
    for r in roads: ax.plot(*zip(*r), color="#c3c5c9", lw=.9 * size, zorder=2)
    w = np.array([2 * n + s["width"] for n, s in zip(near, m.stops)]); k = np.digitize(w, [100, 200.0001, 400.0001]); q = np.array([xy(s["lat"], s["lon"]) for s in m.stops])
    for c in range(4): ax.scatter(*q[k == c].T, s=[9, 12, 17, 34][c] * size ** 2, color=C[c], edgecolor="white", lw=.4, zorder=3 + c)
    if extra == "found": ax.scatter(*np.array([xy(f["lat"], f["lon"]) for f in plan["missing"]]).T, marker="s", s=26 * size ** 2, facecolor="white", edgecolor=BLUE, lw=1.5, zorder=8)
    if extra == "new": ax.scatter(*np.array([xy(f["lat"], f["lon"]) for f in sites]).T, s=55 * size ** 2, color=BLUE, edgecolor="white", lw=1.2, zorder=8)
    ax.set(xlim=(x0 - 150, x1 + 150), ylim=(y0 - 150, y1 + 150), xticks=[], yticks=[], aspect="equal")
    for sp in ax.spines.values(): sp.set_visible(False)
    return int((w > 400).sum())


# 1. three maps
fig, A = plt.subplots(1, 3, figsize=(15, 5.75), facecolor="white")
for ax, near, e, t in zip(A, ([s["near"] for s in m.stops], g.start, now), (None, "found", "new"), ("What the map says", "After looking at satellite pictures", "With ten new crossings")):
    n = draw(ax, near, e); ax.set_title(f"{t}\n", fontsize=14, fontweight="bold", loc="left"); ax.text(0, 1.015, f"{n} stops with a walk over 400 m", transform=ax.transAxes, fontsize=12, color="#5c626d")
H = [plt.Line2D([], [], marker="o", ls="", color=c, ms=8) for c in C] + [plt.Line2D([], [], marker="s", ls="", mfc="white", mec=BLUE, mew=1.6, ms=8), plt.Line2D([], [], marker="o", ls="", color=BLUE, ms=9)]
fig.legend(H, ["under 100 m", "100–200 m", "200–400 m", "over 400 m", "crossing missing from the map", "new crossing"], loc="lower center", ncol=6, frameon=False, fontsize=12)
fig.text(.99, .003, "Roads and stops © OpenStreetMap contributors", ha="right", fontsize=9, color="#5c626d")
fig.subplots_adjust(left=.01, right=.99, top=.9, bottom=.085, wspace=.03); fig.savefig(ROOT / "figures/maps.png", dpi=130); plt.close(fig)

# 2. before and after at the 21 stops
rows = [(s["road"], a["name"], a["before"], a["after"]) for s in sites for a in s["stops"]]; rows.sort(key=lambda r: r[2])
fig, ax = plt.subplots(figsize=(10.5, 7), facecolor="white")
for i, (r, n, b, a) in enumerate(rows): ax.plot([a, b], [i, i], color="#c3c5c9", lw=2.5, zorder=1); ax.scatter(b, i, s=60, color=C[3], zorder=2); ax.scatter(a, i, s=60, color=BLUE, zorder=2)
ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=11); ax.tick_params(length=0); ax.grid(axis="x", color="#eceded"); ax.set_axisbelow(True)
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.set_xlim(0, 1300); ax.set_xlabel("Walk from the bus stop to the point straight across the road, metres", fontsize=11)
mb, ma = np.mean([r[2] for r in rows]), np.mean([r[3] for r in rows])
ax.set_title(f"Ten crossings cut the average walk at {len(rows)} stops from {mb:.0f} m to {ma:.0f} m", loc="left", fontsize=15, fontweight="bold", pad=14)
ax.legend([plt.Line2D([], [], marker="o", ls="", color=C[3], ms=8), plt.Line2D([], [], marker="o", ls="", color=BLUE, ms=8)], ["now", "with ten new crossings"], loc="lower right", frameon=False, fontsize=12)
fig.tight_layout(); fig.savefig(ROOT / "figures/before_after.png", dpi=140); plt.close(fig)

# 3. cover, 3:2
fig = plt.figure(figsize=(12, 8), facecolor=BG); ax = fig.add_axes([.42, 0, .58, 1]); draw(ax, g.start, None, 1.35); h = y1 - y0 + 300; ax.set_xlim(x0 - 150, x0 - 150 + h * .87)
fig.text(.045, .80, "The wrong side\nof the road", fontsize=39, fontweight="bold", va="center", linespacing=1.05)
fig.text(.045, .625, "How far must a Bangkok bus rider\nwalk to get straight across?", fontsize=17, va="center", color="#5c626d", linespacing=1.35)
fig.text(.045, .40, "1,244 m", fontsize=50, fontweight="bold", color=C[3], va="center"); fig.text(.045, .295, "to cross a 20 m road at the\nworst stop, on Sirindhorn Road", fontsize=16, va="center", linespacing=1.35)
fig.text(.045, .04, "Roads and stops © OpenStreetMap contributors", fontsize=10, color="#5c626d"); fig.savefig(ROOT / "figures/cover.png", dpi=125); plt.close(fig)
print(len(rows), mb, ma)
