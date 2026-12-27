# The Wrong Side of the Road

**A map of how far Bangkok's bus riders must walk to get straight across the road, and the ten new crossings that would save them the most.**

Open the map: https://theerawitdev.github.io/wrong-side-of-the-road/

![Three maps: what the map says, after looking at satellite pictures, and with ten new crossings](figures/maps.png)

## The problem

You take the bus to work and the bus home. One of the two stops is on the wrong side of the road. On a wide road with a barrier in the middle, you walk to the next crossing, go over, and walk back.

I measured that walk for 593 bus stops on Bangkok's wide two-way roads. At one stop on Sirindhorn Road it is **1,244 m to cross a road 20 m wide**.

## What I found

- **Half of the worst cases were not real.** OpenStreetMap alone gives 72 stops with a walk over 400 m. Satellite pictures of the worst stretches showed 35 crossings the map does not have. With those added, 35 stops remain.
- **Ten new crossings help 21 stops.** Their average walk falls from **457 m to 80 m**.
- **No other ten sites do better**, among the stretches that could be checked. This is solved exactly, not by trial.

![Walks at 21 stops before and after](figures/before_after.png)

| | Road | Location | Stops helped | Walks now (m) | With the crossing (m) |
|---|---|---|---|---|---|
| 1 | Sirindhorn Road | [13.786628, 100.488665](https://www.google.com/maps/search/?api=1&query=13.786628,100.488665) | 2 | 1244, 1017 | 54, 146 |
| 2 | Sunthon Kosa Road | [13.716664, 100.560461](https://www.google.com/maps/search/?api=1&query=13.716664,100.560461) | 3 | 450, 679, 306 | 32, 210, 132 |
| 3 | Sirindhorn Road | [13.787653, 100.485646](https://www.google.com/maps/search/?api=1&query=13.787653,100.485646) | 2 | 614, 397 | 126, 99 |
| 4 | Ratchawithi Road | [13.763818, 100.540923](https://www.google.com/maps/search/?api=1&query=13.763818,100.540923) | 2 | 394, 365 | 18, 36 |
| 5 | Rama IV Road | [13.719059, 100.563474](https://www.google.com/maps/search/?api=1&query=13.719059,100.563474) | 2 | 345, 351 | 27, 26 |
| 6 | Din Daeng Road | [13.761405, 100.553176](https://www.google.com/maps/search/?api=1&query=13.761405,100.553176) | 3 | 365, 238, 405 | 49, 136, 237 |
| 7 | Sunthon Kosa Road | [13.715518, 100.5633](https://www.google.com/maps/search/?api=1&query=13.715518,100.5633) | 2 | 385, 309 | 44, 70 |
| 8 | Techawanit Road | [13.794818, 100.530663](https://www.google.com/maps/search/?api=1&query=13.794818,100.530663) | 2 | 292, 382 | 44, 73 |
| 9 | Phitsanulok Road | [13.758898, 100.518815](https://www.google.com/maps/search/?api=1&query=13.758898,100.518815) | 1 | 526 | 36 |
| 10 | Rama V Road | [13.782311, 100.523839](https://www.google.com/maps/search/?api=1&query=13.782311,100.523839) | 2 | 163, 366 | 20, 64 |

The same list is in [`outputs/ten_crossings.csv`](outputs/ten_crossings.csv). The 35 crossings missing from the map are in [`outputs/missing_from_map.csv`](outputs/missing_from_map.csv), so that mappers can check and add them.

## What the page does

1. **The map says**: the walk at each stop from OpenStreetMap alone.
2. **After a look from above**: the same, with the missing crossings added. It also lists the roads that nobody can judge from above.
3. **With new crossings**: the ten sites, one at a time, with a picture of each and a link to the street view.
4. **Place your own**: click a road to put a crossing there and compare your choice with the best possible.

It is one HTML file. The map works offline. The site pictures load from Esri.

## How it works

1. **Roads.** Main roads, bus stops and crossings come from OpenStreetMap. I keep stops within 30 m of a primary, secondary or trunk road that has traffic both ways and at least four lanes.
2. **Crossings.** Painted crossings, footbridges and underpasses, BTS and MRT stations, and any traffic light within 30 m of the road.
3. **The walk.** The shortest way along the road to a crossing, the road's width, and the same way back.
4. **The look from above.** For each promising site I straighten the satellite picture along the road, 300 m each way, so the whole stretch reads as one strip. 81 strips were read. Every one of the ten sites was read twice, the second time closer up. The second look matters: of the first 16 sites that had passed one reading, it struck out nine.
5. **The choice.** Possible sites lie every 20 m. An integer programme picks the set that saves the most metres. Stretches hidden by flyovers, train lines or trees are left out: 25 strips were unreadable.

## Checks

`python src/test.py` runs four:

- walking distances at 60 stops match a second method
- no walk is shorter than the straight line to the crossing
- the solver matches trying every combination on 12 small problems
- the published totals add up

## What this does not show

- **Nobody has visited the sites.** An AI model read the satellite strips, and paint can be worn or hidden. A visit must come before any decision.
- **Every stop counts the same.** Passenger counts by stop are not public. With them, the order could change.
- **A crossing is not always safe.** The walk says nothing about signals, speed, lighting or wheelchairs. Whether a site suits a painted crossing, a signal or a bridge is a question for an engineer.
- **The hidden roads may hold worse gaps.** Rama IX and Vibhavadi Rangsit have walks around 1 km on the map. The page lists where to look first.
- **Traffic lights count as crossings**, even where no walking phase exists. True walks may be longer.

## Run it

```
sh src/00_download.sh            # about 15 MB from OpenStreetMap
python src/05_plan.py            # measure and choose (runs 01 and 02)
python src/06_web.py             # build the page
python src/07_figures.py
python src/test.py
```

Needs Python 3 with numpy, scipy, matplotlib and Pillow. `src/03_strips.py` draws the strips and `src/04_record.py` saves what was seen on them, in `data/checked.json`. OpenStreetMap changes daily, so a new download can shift the figures.

## Credits

Roads, stops and crossings © OpenStreetMap contributors, under the Open Database Licence. Data in `data/` and `outputs/` is derived from it and carries the same licence. Satellite pictures: Esri, Vantor, Earthstar Geographics and the GIS User Community; none are stored here. The code is under the MIT licence.

Made with substantial help from Claude (Anthropic): the code, the reading of the satellite strips, and the text.
