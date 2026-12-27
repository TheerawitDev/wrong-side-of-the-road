"""Save what was seen on the strips. Usage: python src/04_record.py "3:b110; 1:p257,p407; 2:none; 4:unclear"
b = footbridge, p = painted crossing, the number is the distance in metres printed under the strip.
Add "plan" as a second argument for the close second look (src/03_strips.py ... plan)."""
import json, sys
from network import *
close = sys.argv[2:] == ["plan"]; P = json.loads((ROOT / ("raw/paths_plan.json" if close else "raw/paths.json")).read_text(encoding="utf8")); f = ROOT / "data/checked.json"
D = json.loads(f.read_text(encoding="utf8")) if f.exists() else []
rnd = max([d["round"] for d in D], default=0) + 1
for part in sys.argv[1].split(";"):
    k, v = part.strip().split(":"); path = P["paths"][k]; la, lo = path[min(len(path) - 1, round(P["mid"][k]))]
    row = dict(round=rnd, rank=int(k), close=close, road=P["road"][k], lat=round(la, 6), lon=round(lo, 6), found=[])
    if v in ("none", "unclear"): row["status"] = v
    else:
        row["status"] = "has crossing"
        for x in v.split(","):
            a, o = path[min(len(path) - 1, int(x[1:]))]; row["found"].append(dict(kind={"b": "footbridge", "p": "painted"}[x[0]], lat=round(a, 6), lon=round(o, 6)))
    D.append(row)
f.write_text(json.dumps(D, ensure_ascii=False, indent=1), encoding="utf8"); print("round", rnd, len(D), "strips read so far")
