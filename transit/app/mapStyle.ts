import type { StyleSpecification, LayerSpecification } from "maplibre-gl";

// Use identical geometry and label priorities so a theme change keeps the map legible.
export function campusStyle(dark: boolean): StyleSpecification {
  const colors = dark
    ? {
        ground: "#183b2a",
        lawn: "#1b492e",
        wood: "#123924",
        block: "#26312f",
        building: "#535d68",
        road: "#727f8e",
        water: "#0a324f",
        text: "#f2f7ff",
        halo: "#182426",
      }
    : {
        ground: "#d0e8b9",
        lawn: "#b6de98",
        wood: "#94cb82",
        block: "#e1e1d8",
        building: "#c6c1b7",
        road: "#ffffff",
        water: "#81c8f5",
        text: "#28343d",
        halo: "#ffffff",
      };
  const layers: LayerSpecification[] = [
    {
      id: "base",
      type: "background",
      paint: { "background-color": colors.ground },
    },
    {
      id: "blocks",
      type: "fill",
      source: "tiles",
      "source-layer": "landuse",
      paint: {
        "fill-color": [
          "match",
          ["get", "class"],
          [
            "school",
            "university",
            "recreation_ground",
            "grass",
            "cemetery",
            "park",
          ],
          colors.lawn,
          colors.block,
        ],
      },
    },
    {
      id: "parks",
      type: "fill",
      source: "tiles",
      "source-layer": "park",
      paint: { "fill-color": colors.lawn },
    },
    {
      id: "vegetation",
      type: "fill",
      source: "tiles",
      "source-layer": "landcover",
      paint: {
        "fill-color": [
          "match",
          ["get", "class"],
          "wood",
          colors.wood,
          colors.lawn,
        ],
      },
    },
    {
      id: "river",
      type: "fill",
      source: "tiles",
      "source-layer": "water",
      paint: { "fill-color": colors.water },
    },
    {
      id: "buildings",
      type: "fill",
      source: "tiles",
      "source-layer": "building",
      paint: {
        "fill-color": colors.building,
        "fill-outline-color": dark ? "#34414b" : "#bcb8ae",
      },
    },
  ];
  // Beyond neighborhood zoom the bus is at geographic scale. Give streets
  // representative widths by road class rather than freezing them at z17.
  // Draw all casings first to keep the pavement connected at intersections.
  for (const curb of [true, false])
    for (const [id, classes, width, closeWidth] of [
      ["paths", ["path", "track"], 0.65, 23],
      ["local", ["minor", "service"], 2, 104],
      ["streets", ["secondary", "tertiary"], 2.6, 132],
      ["arterial", ["motorway", "trunk", "primary"], 4, 162],
    ] as const) {
      if (curb && id === "paths") continue;
      layers.push({
        id: curb ? id + "-curb" : id,
        type: "line",
        minzoom: curb ? 17 : 0,
        source: "tiles",
        "source-layer": "transportation",
        filter: [
          "all",
          ["==", ["geometry-type"], "LineString"],
          ["match", ["get", "class"], [...classes], true, false],
        ],
        layout: { "line-cap": "round", "line-join": "round" },
        paint: {
          "line-color": curb
            ? dark
              ? "#85909e"
              : "#faf8f2"
            : [
                "interpolate",
                ["linear"],
                ["zoom"],
                17,
                colors.road,
                19,
                id === "paths" ? colors.road : dark ? "#4b5666" : "#cecac4",
              ],
          "line-opacity": curb
            ? ["interpolate", ["linear"], ["zoom"], 17, 0, 18, 1]
            : id === "paths"
              ? 0.6
              : 1,
          "line-width": [
            "interpolate",
            ["exponential", 1.3],
            ["zoom"],
            10,
            width * 0.32,
            13,
            width,
            17,
            width * 4,
            18,
            (closeWidth + (curb ? 12 : 0)) / 4,
            19,
            (closeWidth + (curb ? 12 : 0)) / 2,
            20,
            closeWidth + (curb ? 12 : 0),
          ],
        },
      });
    }
  // Low relief keeps neighboring roofs from hiding a vehicle on older phones.
  // Only use mapped building features with a tile-supplied render height.
  layers.push({
    id: "building-relief",
    type: "fill-extrusion",
    minzoom: 17,
    source: "tiles",
    "source-layer": "building",
    filter: ["has", "render_height"],
    paint: reliefPaint(dark),
  });
  for (const water of [true, false]) {
    layers.push({
      id: water ? "river-name" : "road-names",
      type: "symbol",
      source: "tiles",
      "source-layer": water ? "waterway" : "transportation_name",
      ...(water
        ? { filter: ["==", "class", "river"] as ["==", string, string] }
        : {}),
      minzoom: water ? 10 : 14,
      layout: {
        "symbol-placement": "line",
        "text-field": ["get", "name"],
        "text-font": ["Noto Sans Regular"],
        "text-size": water ? 15 : 12,
        "symbol-spacing": 450,
      },
      paint: {
        "text-color": water ? (dark ? "#92d9ff" : "#155389") : colors.text,
        "text-halo-color": water ? colors.water : colors.halo,
        "text-halo-width": 1.5,
      },
    });
  }
  return {
    version: 8,
    sources: {
      tiles: { type: "vector", url: "https://tiles.openfreemap.org/planet" },
    },
    glyphs: "https://tiles.openfreemap.org/fonts/{fontstack}/{range}.pbf",
    layers,
  };
}

export function reliefPaint(
  dark: boolean,
): Extract<LayerSpecification, { type: "fill-extrusion" }>["paint"] {
  return {
    "fill-extrusion-color": dark ? "#465463" : "#e3dacf",
    "fill-extrusion-height": [
      "interpolate",
      ["linear"],
      ["zoom"],
      17,
      0,
      18,
      [
        "case",
        ["boolean", ["feature-state", "ruCovered"], false],
        0,
        ["min", 8, ["max", 0, ["to-number", ["get", "render_height"], 0]]],
      ],
    ],
    "fill-extrusion-opacity": 0.91,
  };
}
