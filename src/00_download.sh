#!/bin/sh
# Download the OpenStreetMap extracts (about 15 MB) into raw/. The box is about 1.6 km wider than the study area on every side.
mkdir -p raw; B="(13.685,100.470,13.815,100.615)"; U=https://overpass-api.de/api/interpreter
get() { curl -s -m 170 -A "urban-crossing-study/1.0" --data-urlencode "data=[out:json][timeout:150];($2);out body $3 qt;" $U -o raw/$1 -w "$1 %{http_code} %{size_download}\n"; }
get crossings.json "node[highway=crossing]$B;" &
get stops.json "node[highway=bus_stop](13.700,100.485,13.800,100.600);" &
wait
get signals.json "node[highway=traffic_signals]$B;" &
get stations.json "node[railway=subway_entrance]$B;node[railway=station]$B;node[railway=stop]$B;node[public_transport=station]$B;" &
wait
get roads.json "way[highway~\"^(primary|secondary|trunk|footway|path|steps|pedestrian|corridor|elevator)\$\"]$B;" geom
curl -s -m 60 -A "urban-crossing-study/1.0" --data-urlencode "data=[out:json][timeout:50];way[waterway=river](13.69,100.47,13.81,100.61);out geom;" $U -o raw/river.json
