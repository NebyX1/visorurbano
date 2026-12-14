"""Extraer calles y referencias de un archivo de distribución Geofabrik Uruguay (ODbL)."""

import json
import sys
from pathlib import Path

import osmium

cities = {"minas": (-55.2374, -34.3776), "varela": (-54.534, -33.454)}
draw = {key: [] for key in cities}


def city(x, y):
    for key, (cx, cy) in cities.items():
        if abs(x - cx) < 0.064 and abs(y - cy) < 0.054:
            return key


def item(tags):
    if tags.get("highway"):
        return tags["highway"]
    if tags.get("waterway"):
        return "rio"
    if tags.get("railway") == "rail":
        return "tren"
    if tags.get("natural") == "water":
        return "agua"
    if tags.get("natural") in ("wood", "scrub", "grassland") or tags.get("landuse") in (
        "forest",
        "grass",
        "meadow",
        "cemetery",
        "recreation_ground",
    ):
        return "verde"
    if tags.get("leisure") in (
        "park",
        "pitch",
        "stadium",
        "garden",
        "playground",
        "sports_centre",
        "nature_reserve",
    ):
        return "parque"
    if tags.get("building"):
        return "edificio"
    if tags.get("landuse") in ("commercial", "industrial", "residential", "retail"):
        return "urbano"


class Roads(osmium.SimpleHandler):
    def node(self, n):
        if not n.tags.get("name"):
            return
        place = (
            n.tags.get("amenity")
            or n.tags.get("tourism")
            or n.tags.get("leisure")
            or n.tags.get("place")
        )
        if place in (
            "hospital",
            "clinic",
            "university",
            "theatre",
            "townhall",
            "place_of_worship",
            "bus_station",
            "museum",
            "stadium",
            "park",
            "city",
            "town",
            "suburb",
            "neighbourhood",
        ):
            key = city(n.location.lon, n.location.lat)
            if key:
                draw[key].append(
                    [
                        "poi-" + place,
                        n.tags["name"],
                        [[round(n.location.lon, 6), round(n.location.lat, 6)]],
                    ]
                )

    def way(self, w):
        if not w.nodes or not w.nodes[0].location.valid():
            return
        key = city(w.nodes[0].lon, w.nodes[0].lat)
        if not key:
            return
        kind = item(w.tags)
        if not kind:
            return
        pts = [
            [round(n.lon, 6), round(n.lat, 6)] for n in w.nodes if n.location.valid()
        ]
        if len(pts) < 2:
            return
        name = w.tags.get("name", "")
        draw[key].append([kind, name if kind != "edificio" else "", pts])
        place = w.tags.get("amenity") or w.tags.get("tourism") or w.tags.get("leisure")
        if name and place in (
            "hospital",
            "university",
            "theatre",
            "townhall",
            "place_of_worship",
            "bus_station",
            "museum",
            "stadium",
            "park",
        ):
            draw[key].append(
                [
                    "poi-" + place,
                    name,
                    [[round(sum(p[i] for p in pts) / len(pts), 6) for i in (0, 1)]],
                ]
            )


Roads().apply_file(sys.argv[1], locations=True)
for key, rows in draw.items():
    print(key, len(rows))
    Path("frontend/public/" + key + ".json").write_text(
        json.dumps(rows, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
