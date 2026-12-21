# /// script
# requires-python = ">=3.11"
# dependencies = ["osmium==4.4.0"]
# ///
"""Make a small, repeatable walking extract without a statewide location index."""

import hashlib
import sys
from pathlib import Path

import osmium
from graph import BOUNDS, inside, write_json

SOURCE = "https://download.geofabrik.de/north-america/us/new-jersey/new-jersey-261220.osm.pbf"
SHA256 = "a5a8e9d30f38b683b0c4a8e252fd46f9931961b54d9b094fc69407bf86b600e6"
FIELDS = {
    "operator",
    "network",
    "bus",
    "ref",
    "direction",
    "local_ref",
    "route_ref",
    "shelter",
    "bench",
    "highway",
    "footway",
    "path",
    "pedestrian",
    "access",
    "foot",
    "bicycle",
    "motor_vehicle",
    "sidewalk",
    "sidewalk:left",
    "sidewalk:right",
    "sidewalk:both",
    "oneway:foot",
    "bridge",
    "tunnel",
    "layer",
    "level",
    "indoor",
    "area",
    "barrier",
    "crossing",
    "crossing:markings",
    "crossing:signals",
    "kerb",
    "tactile_paving",
    "railway",
    "surface",
    "smoothness",
    "width",
    "incline",
    "ramp",
    "ramp:wheelchair",
    "step_count",
    "wheelchair",
    "lit",
    "name",
    "service",
    "public_transport",
    "construction",
    "foot:forward",
    "foot:backward",
    "foot:conditional",
    "access:conditional",
    "oneway:foot:conditional",
    "opening_hours",
    "conveying",
    "ford",
    "entrance",
}


def extract(path):
    with path.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != SHA256:
        raise ValueError(
            f"Unexpected source SHA-256 {digest}, check the pinned download"
        )
    reader = osmium.FileProcessor(path, osmium.osm.NODE)
    timestamp = reader.header.get("osmosis_replication_timestamp")
    nodes = {}
    for node in reader:
        location = node.location
        if inside(location.lon, location.lat):
            nodes[node.id] = [
                location.lon,
                location.lat,
                {k: v for k, v in node.tags if k in FIELDS},
            ]
    ways = []
    used = set()
    for way in osmium.FileProcessor(path, osmium.osm.WAY).with_filter(
        osmium.filter.KeyFilter("highway")
    ):
        refs = [n.ref for n in way.nodes]
        if not nodes.keys().isdisjoint(refs):
            # Keep missing references as breaks, never stitch a boundary excursion.
            ways.append([way.id, refs, {k: v for k, v in way.tags if k in FIELDS}])
            used.update(refs)
    # Retain standalone platform points and route membership for offline review.
    routes = {}
    for relation in osmium.FileProcessor(path, osmium.osm.RELATION).with_filter(
        osmium.filter.TagFilter(("route", "bus"))
    ):
        ref = relation.tags.get("ref")
        if not ref:
            continue
        for member in relation.members:
            if (
                member.type == "n"
                and member.ref in nodes
                and nodes[member.ref][2].get("highway") == "bus_stop"
            ):
                routes.setdefault(member.ref, {})[relation.id] = ref
    if not ways:
        raise ValueError("No highways in extract")
    return {
        "source": {
            "url": SOURCE,
            "sha256": digest,
            "timestamp": timestamp,
            "bounds": BOUNDS,
            "attribution": "© OpenStreetMap contributors",
            "license": "https://www.openstreetmap.org/copyright",
        },
        "nodes": {
            i: v
            for i, v in nodes.items()
            if i in used
            or v[2].get("highway") == "bus_stop"
            or v[2].get("public_transport") == "platform"
        },
        "ways": ways,
        "platformRoutes": routes,
    }


if __name__ == "__main__":
    write_json(Path(sys.argv[2]), extract(Path(sys.argv[1])))
