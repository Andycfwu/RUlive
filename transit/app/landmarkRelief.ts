import type { Feature, MultiPolygon, Polygon } from "geojson";
import type {
  GeoJSONSource,
  Map as GLMap,
  MapSourceDataEvent,
} from "maplibre-gl";
import { overlapsBuilding, type Bounds } from "./landmarks.ts";
import { reliefPaint } from "./mapStyle.ts";

// OpenFreeMap merges many independent footprints with identical properties
// into a single tile feature. Hiding that ID alone can erase hundreds of
// unrelated buildings. Keep the non-matching parts with the original paint.
type Building = Feature<Polygon | MultiPolygon>;
export function splitFootprints(
  geometry: Building["geometry"],
  masks: Bounds[],
) {
  const polygons =
    geometry.type === "Polygon" ? [geometry.coordinates] : geometry.coordinates;
  const keep = polygons.filter(([ring]) => {
    const b = {
      left: Infinity,
      right: -Infinity,
      top: Infinity,
      bottom: -Infinity,
    };
    for (const [lng, lat] of ring) {
      b.left = Math.min(b.left, lng);
      b.right = Math.max(b.right, lng);
      b.top = Math.min(b.top, lat);
      b.bottom = Math.max(b.bottom, lat);
    }
    return !masks.some((m) => overlapsBuilding(b, m));
  });
  return keep.length === polygons.length ? undefined : keep;
}

export function replaceRelief(map: GLMap, dark: boolean, masks: Bounds[]) {
  const original = map.getSource("tiles");
  const name = "landmark-neighbors";
  const target = (id: string | number) => ({
    source: "tiles",
    sourceLayer: "building",
    id,
  });
  const hidden = new Set<number | string>();
  let queued = 0,
    closed = false;
  function update() {
    queued = 0;
    if (
      closed ||
      !original ||
      map.getSource("tiles") !== original ||
      !map.getLayer("building-relief")
    )
      return;
    const features: Building[] = [];
    const affected = new Set<string | number>();
    for (const feature of map.querySourceFeatures("tiles", {
      sourceLayer: "building",
    })) {
      const id = feature.id;
      if (id == null || !("render_height" in feature.properties)) continue;
      const geometry = feature.geometry;
      if (geometry.type !== "Polygon" && geometry.type !== "MultiPolygon")
        continue;
      const parts = splitFootprints(geometry, masks);
      if (!parts) continue;
      affected.add(id);
      if (parts.length)
        features.push({
          type: "Feature",
          properties: { render_height: feature.properties.render_height },
          geometry: { type: "MultiPolygon", coordinates: parts },
        });
    }
    if (
      affected.size === hidden.size &&
      [...affected].every((id) => hidden.has(id))
    )
      return;
    const data = { type: "FeatureCollection" as const, features };
    const source = map.getSource<GeoJSONSource>(name);
    if (source) source.setData(data);
    else if (features.length) {
      // Retile the remaining neighbors at street scale. A whole z14 tile
      // would submit hundreds of offscreen roofs for each moving frame.
      map.addSource(name, { type: "geojson", data, maxzoom: 17 });
      map.addLayer(
        {
          id: name,
          type: "fill-extrusion",
          source: name,
          minzoom: 17,
          paint: { ...reliefPaint(dark), "fill-extrusion-opacity": 1 },
        },
        "building-relief",
      );
    }
    for (const id of hidden)
      if (!affected.has(id)) {
        map.removeFeatureState(target(id), "ruCovered");
        hidden.delete(id);
      }
    for (const id of affected)
      if (!hidden.has(id)) {
        map.setFeatureState(target(id), { ruCovered: true });
        hidden.add(id);
      }
  }
  function schedule(event?: MapSourceDataEvent) {
    if (
      !queued &&
      (!event ||
        (event.sourceId === "tiles" &&
          (event.tile || event.sourceDataType === "content")))
    )
      queued = requestAnimationFrame(update);
  }
  map.on("sourcedata", schedule);
  schedule();
  return () => {
    closed = true;
    cancelAnimationFrame(queued);
    map.off("sourcedata", schedule);
    if (!original || map.getSource("tiles") !== original) return;
    for (const id of hidden) map.removeFeatureState(target(id), "ruCovered");
    if (map.getLayer(name)) map.removeLayer(name);
    if (map.getSource(name)) map.removeSource(name);
  };
}
