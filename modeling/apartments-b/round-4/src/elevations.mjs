// Adapted from master-round-3/tools/rear.mjs. Generate editable quads, never patch an assembly.
import { readFileSync as read, writeFileSync as write } from "node:fs";
import assert from "node:assert/strict";
const source = JSON.parse(read("../../../master-round-3/rear/geometry.json"));
const report = { input: source.sha256, elevations: {} },
  meshes = {};
const masonry = "RUL_B_RearAshlar",
  terra = "RUL_B_Terra",
  metal = "B_Cap",
  pearl = "B_Door",
  seal = "B_Gasket",
  dark = "B_Shadow",
  glass = "B_ResidentialGlass",
  reveal = "RUL_B_Reveal",
  brick = "B_BuffBrick",
  steel = "RUL_B_Satin",
  opaque = "B_Spandrel",
  grey = "RUL_B_Louver";
const doorP = -17.9,
  doorC = -19.3;
const hinge = 1.624255,
  outer = (u) => 54.659341 + (u - hinge) * (u < hinge ? 0.026298 / 47.119004 : 0.043447 / 23.734382);
const inner = (u) => 39.206113 - (u + 19.327549) * 0.001749;
function elevation(parking) {
  const id = parking ? "Parking" : "Court",
    origin = parking ? doorP : doorC,
    sign = parking ? -1 : 1;
  const U = (x) => origin + sign * x,
    V = parking ? outer : inner;
  const lo = parking ? origin - 25.358637 : -31.079 - origin,
    hi = parking ? origin + 45.494749 : -2.29 - origin;
  const data = (report.elevations[id] = {
    origin,
    wallV: V(origin),
    bounds: [lo, hi],
    windows: [],
    service: [],
    upper: [],
  });
  const batches = new Map(),
    lip = parking ? 35.033 : 35.092;

  function quad(key, ...coords) {
    if (!batches.has(key)) batches.set(key, []);
    batches
      .get(key)
      .push(
        coords.map(([x, z, d]) => [
          U(x),
          V(U(x)) - sign * d,
          z,
          key === brick ? (sign * U(x)) / 3.12 : x / 2.44,
          (z - (key === brick ? 40.53 : 35.24)) / (key === brick ? 3.2 : 2.44),
        ]),
      );
  }
  const face = (m, l, r, a, b, d = 0) => {
    if (r - l < 1e-6 || b - a < 1e-6) return;
    if (parking && (m === masonry || m === brick) && l < origin - hinge && r > origin - hinge) {
      face(m, l, origin - hinge, a, b, d);
      face(m, origin - hinge, r, a, b, d);
      return;
    }
    quad(m, [l, a, d], [r, a, d], [r, b, d], [l, b, d]);
  };
  function returns(m, l, r, a, b, front, back) {
    const p = [
      [l, a],
      [r, a],
      [r, b],
      [l, b],
    ];
    for (let i = 0; i < 4; i++) {
      const x = p[i],
        y = p[(i + 1) % 4];
      quad(m, [...x, front], [...y, front], [...y, back], [...x, back]);
    }
  }
  function solid(m, l, r, a, b, d, back) {
    face(m, l, r, a, b, d);
    returns(m, l, r, a, b, back, d);
    quad(m, [l, b, back], [r, b, back], [r, a, back], [l, a, back]);
  }
  // Opening returns, tinted glass and a separate shadow liner.
  function cut(l, r, a, b, d = 0, depth = 0.116, glazed = true) {
    returns(reveal, l, r, a, b, d, d - depth - 0.2);
    face(dark, l, r, a, b, d - depth - 0.196);
    if (glazed) face(glass, l, r, a, b, d - depth);
  }
  function frame(l, r, a, b, cols, rows, d = 0, w = 0.055) {
    for (const x of [l + w / 2, ...cols, r - w / 2]) {
      face(seal, x - w * 0.64, x + w * 0.64, a, b, d - 0.083);
      face(metal, x - w / 2, x + w / 2, a, b, d - 0.047);
      for (const edge of [x - w / 2, x + w / 2])
        quad(
          steel,
          [edge, a, d - 0.047],
          [edge, b, d - 0.047],
          [edge, b, d - 0.125],
          [edge, a, d - 0.125],
        );
    }
    for (const z of [a + w / 2, ...rows, b - w / 2]) {
      face(seal, l, r, z - w * 0.66, z + w * 0.66, d - 0.085);
      face(metal, l, r, z - w / 2, z + w / 2, d - 0.043);
    }
  }
  function trim(l, r, a, b, cols, rows, d = 0) {
    cut(l, r, a, b, d);
    frame(l, r, a, b, cols, rows, d);
    solid(metal, l - 0.025, r + 0.025, a - 0.055, a + 0.012, d + 0.054, d - 0.135);
  }
  function pier(l, r, a = 30, b = 40.69) {
    face(masonry, l, r, a, b);
    if (a === 30) face("RUL_B_Plinth", l, r, 34.76, 35.27, 0.012);
  }
  function entrance() {
    const side = parking ? 2.99 : 2.08,
      w = 1.74,
      head = lip + 2.5,
      top = parking ? 38.393 : 38.46;
    data.main = {
      lip,
      head,
      top,
      canopyWidth: parking ? 6.82 : 4.66,
      projection: parking ? 1.56 : 1.14,
    };
    if (parking) {
      for (const [l, r] of [
        [-side, -2.4],
        [2.4, side],
      ])
        face(terra, l, r, 30, 40.69);
      for (const [l, r] of [
        [-2.4, -w],
        [w, 2.4],
      ]) {
        solid(pearl, l, r, 34.85, head, 0.022, -0.27);
        face(steel, l, r, lip + 1.23, lip + 1.247, 0.026);
      }
      trim(-2.4, 2.4, top, 40.69, [-1.46, -0.24, 0.22, 1.46], [38.94]);
      for (const [l, r] of [
        [-2.34, -1.51],
        [1.51, 2.34],
      ]) {
        face(seal, l, r, 38.55, 38.82, -0.103);
        solid(metal, l, r, 38.49, 38.55, -0.03, -0.115);
      }
    } else {
      face(terra, -3.39, -side, 30, 40.69);
      solid(pearl, -side, -w, 34.85, 40.69, 0.036, -0.28);
      for (let z = lip + 0.62; z < 40.65; z += 0.62) face(steel, -side, -w, z, z + 0.014, 0.04);
      pier(w, side);
      trim(-w, w, top, 40.69, [-0.74, 0.74], [38.99]);
    }
    const half = data.main.canopyWidth / 2,
      proj = data.main.projection;
    // Main lower fascia, separate pale noses and shadow joints. Projection to outermost edge.
    const cap = half - 0.22;
    solid(pearl, -cap, cap, head, top - 0.412, proj - 0.155, -0.2);
    solid(seal, -cap, cap, top - 0.412, top - 0.383, proj - 0.174, -0.04);
    solid(pearl, -half + 0.08, half - 0.08, top - 0.383, top - 0.207, proj - 0.023, -0.045);
    solid(steel, -half + 0.086, half - 0.086, top - 0.207, top - 0.173, proj - 0.066, -0.045);
    solid(metal, -half, half, top - 0.173, top, proj, -0.096);
    face(steel, -0.011, 0.011, head + 0.009, top - 0.416, proj - 0.151);
    for (const x of [-half * 0.88, 0, half * 0.88]) {
      face(steel, x - 0.009, x + 0.009, top - 0.38, top - 0.209, proj - 0.019);
      face(steel, x - 0.009, x + 0.009, top - 0.17, top - 0.002, proj + 0.004);
    }
    // Separate drip and soffit returns, no added lights.
    solid(steel, -half + 0.1, half - 0.1, top - 0.402, top - 0.383, proj - 0.033, proj - 0.056);
    for (const x of [-cap / 3, cap / 3])
      quad(
        steel,
        [x - 0.011, head - 0.003, 0],
        [x + 0.011, head - 0.003, 0],
        [x + 0.011, head - 0.003, proj - 0.158],
        [x - 0.011, head - 0.003, proj - 0.158],
      );
    cut(-w, w, lip, head, 0, 0.257, false);
    face("B_ShopGlass", -w, w, lip + 0.025, head, -0.254);
    for (const x of [-w + 0.04, -0.945, 0.945, w - 0.04])
      solid(pearl, x - 0.041, x + 0.041, lip, head, -0.156, -0.29);
    solid(pearl, -w, w, head - 0.09, head, -0.142, -0.29);
    const leafH = lip + 2.28;
    solid(steel, -0.92, 0.92, leafH, leafH + 0.05, -0.16, -0.285);
    for (const [l, r] of [
      [-w + 0.075, -0.983],
      [0.983, w - 0.075],
    ]) {
      solid(metal, l, r, lip + 0.901, lip + 0.94, -0.15, -0.268);
    }
    for (const side of [-1, 1]) {
      const l = side === 1 ? 0.012 : -0.903,
        r = side === 1 ? 0.903 : -0.012;
      for (const x of [l + 0.054, r - 0.054])
        solid(pearl, x - 0.054, x + 0.054, lip + 0.01, leafH, -0.119, -0.273);
      for (const [a, b] of [
        [lip + 0.01, lip + 0.235],
        [lip + 0.93, lip + 0.973],
        [leafH - 0.134, leafH],
      ])
        solid(pearl, l + 0.108, r - 0.108, a, b, -0.122, -0.269);
      const x = side * 0.105;
      solid(steel, x - 0.017, x + 0.017, lip + 0.854, lip + 1.202, -0.033, -0.067);
      for (const h of [0.88, 1.162])
        solid(steel, x - 0.015, x + 0.015, lip + h, lip + h + 0.025, -0.047, -0.122);
      face(metal, ...(side < 0 ? [-w, -0.944] : [0.944, w]), lip, lip + 0.045, -0.132);
    }
    solid(steel, -w, w, lip - 0.125, lip, 0.127, -0.46);
  }
  // Photo 1. The base of the brick is H 40.69. Approx. 61 px/m at the entry.
  // Perspective correction makes the right-hand corner meet the footprint.
  const px = (p) => (p - 1944) / (60.8 + 0.00255 * (p - 1944));
  const bays = parking
    ? [
        [73, 149],
        [177, 246],
        [333, 394, "single"],
        [485, 556],
        [586, 654],
        [743, 816],
        [868, 945],
        [988, 1057],
        [1175, 1278, "pair"],
        [1330, 1432, "pair"],
        [1498, 1575],
        [1612, 1690, "single"],
        [2219, 2304],
        [2344, 2430],
        [2554, 2646],
        [2681, 2818, "pair"],
        [2866, 3004, "pair"],
        [3040, 3134],
        [3544, 3646],
      ].map(([l, r, k]) => [px(l), px(r), k])
    : [
        [-7.91, -6.57],
        [-5.58, -4.66, "louver"],
        [4.03, 5.38],
        [6.88, 8.25],
      ];
  let prev = lo;
  for (const [l, r, kind] of [
    ...bays,
    [parking ? -2.99 : -3.39, parking ? 2.99 : 2.08, "primary"],
  ].sort((a, b) => a[0] - b[0])) {
    assert(l >= prev && r <= hi);
    pier(prev, l);
    prev = r;
    if (kind === "primary") {
      entrance();
      continue;
    }
    if (kind === "louver") {
      pier(l, r, 30, 39.1);
      cut(l, r, 39.1, 40.69, 0, 0.12, false);
      for (let z = 39.15; z < 40.66; z += 0.109) solid(grey, l, r, z, z + 0.037, -0.02, -0.14);
      continue;
    }
    const u = U((l + r) / 2),
      a = parking
        ? u < -38
          ? 35.81
          : u < -26
            ? 35.58
            : u > 1
              ? 35.96
              : 35.43
        : l > 6
          ? 35.98
          : 35.44;
    const mid = (l + r) / 2;
    if (kind) {
      const bottom = source.elevations.Parking.service[data.service.length].bottom;
      const h = bottom + 2.27;
      data.service.push({ u, kind, bottom, width: r - l });
      pier(l, r, 30, bottom - 0.075);
      cut(l, r, bottom, h, 0, 0.128, false);
      solid(steel, l, r, bottom - 0.115, bottom, 0.13, -0.2);
      const end = kind === "single" && r - l > 1.15 ? r - 0.32 : r;
      face(grey, l + 0.033, end - 0.033, bottom, h - 0.04, -0.078);
      // Flush solid-door perimeter, stepped opaque header below the glazed fanlight.
      for (const x of [l + 0.017, end - 0.017])
        solid(steel, x - 0.017, x + 0.017, bottom, h, -0.046, -0.122);
      solid(steel, l, end, h - 0.047, h, -0.045, -0.116);
      face(seal, l + 0.04, r - 0.04, h + 0.064, h + 0.158, -0.098);
      solid(metal, l + 0.02, r - 0.02, h + 0.16, h + 0.202, -0.039, -0.118);
      if (end < r) {
        face(glass, end, r, bottom, h, -0.132);
        face(metal, end - 0.035, end + 0.025, bottom, h, -0.049);
      }
      if (kind === "pair") face(seal, mid - 0.012, mid + 0.012, bottom, h, -0.067);
      const handle = kind === "pair" ? mid + 0.09 : end - 0.14;
      solid(steel, handle - 0.066, handle + 0.066, bottom + 1, bottom + 1.034, -0.015, -0.09);
      trim(
        l,
        r,
        h,
        40.69,
        kind === "pair" ? [l + (r - l) / 3, r - (r - l) / 3] : [end < r ? end : mid],
        [38.42, 38.94],
      );
      face(opaque, l + 0.04, r - 0.04, h + 0.22, 38.39, -0.105);
    } else {
      data.windows.push({ u, width: r - l, sill: a });
      pier(l, r, 30, a);
      // Read the asymmetry of the lights where the stiles are visible.
      const split = parking
        ? [0.32, 0.68, 0.32, 0.68, 0.68, 0.32, 0.68, 0.68, 0.68, 0.32, 0.68, 0.68, 0.68]
        : [0.32, 0.32, 0.68];
      const fraction = split[data.windows.length - 1],
        x = l + (r - l) * fraction;
      trim(l, r, a, 40.69, [x], [a + 0.41, 37.42, 38.42, 38.89]);
      // Narrow insert within the wider light. The obscured lower panes stay simple.
      const p = fraction < 0.5 ? x : l,
        q = fraction < 0.5 ? r : x;
      solid(metal, p + 0.032, q - 0.032, 38.47, 38.527, -0.028, -0.111);
      solid(metal, p + 0.032, q - 0.032, 38.82, 38.86, -0.028, -0.111);
      for (const edge of [p + 0.056, q - 0.056])
        face(metal, edge - 0.024, edge + 0.024, 38.527, 38.82, -0.029);
      face(opaque, p + 0.08, q - 0.08, 38.528, 38.82, -0.101);
      face(opaque, l + 0.04, r - 0.04, 37.44, 38.39, -0.105);
    }
  }
  pier(prev, hi);
  if (parking) {
    // Generic spacing survives at the far left outside the screenshot.
    const rows = Array.from({ length: 6 }, (_, i) => [42.255 + 3.22 * i, 44.035 + 3.22 * i]);
    const runs = [
      [-42.47, -40.65],
      [-38.73, -37.62],
      [-35.69, -33.87],
      ...[
        [110, 166],
        [237, 298],
        [481, 541],
        [604, 665],
        [766, 825],
        [858, 919],
        [1019, 1124],
        [1227, 1289],
        [1324, 1388],
        [1514, 1579],
        [1614, 1679],
        [2227, 2299],
        [2335, 2412],
        [2559, 2633],
        [2672, 2752],
        [2911, 2993],
        [3031, 3112],
        [3530, 3705],
      ].map(([l, r]) => [px(l), px(r)]),
      [-2.99, 2.99],
    ].sort((a, b) => a[0] - b[0]);
    face(brick, lo, hi, 40.69, 42.255);
    face(brick, lo, hi, 60.135, 61.545);
    let last = lo;
    for (const [l, r] of runs) {
      assert(l >= last && r <= hi);
      face(brick, last, l, 42.255, 60.135);
      last = r;
      data.upper.push([l, r]);
      if (l === -2.99) {
        for (const [low, high] of [
          [42.255, rows[3][1]],
          [rows[4][0], 60.135],
        ]) {
          face(terra, l, -2.4, low, high);
          face(terra, 2.4, r, low, high);
        }
        face(brick, l, r, rows[3][1], rows[4][0]);
        for (const [i, [a, b]] of rows.entries()) {
          const stop = i === 3 || i === 5,
            top = stop ? b : a + 3.22;
          trim(-2.4, 2.4, a, top, [-1.46, -0.24, 0.22, 1.46], stop ? [] : [a + 0.36, a + 2.08]);
          if (!stop) {
            for (const [left, right] of [
              [-2.33, -1.51],
              [1.51, 2.33],
            ])
              face(seal, left, right, a + 0.077, a + 0.26, -0.101);
            face(opaque, -2.4, 2.4, top - 0.44, top - 0.064, -0.102);
            solid(steel, -2.43, 2.43, top - 0.19, top - 0.097, 0.144, -0.062);
          }
        }
        continue;
      }
      for (const [i, [a, b]] of rows.entries()) {
        // Two paired-height corner lights appear at the right edge of P1.
        // Keep the two highest, obscured tiers at the previous spacing.
        if (l > 24 && i < 4) {
          if (i % 2) continue;
          const high = rows[i + 1][1],
            w = r - l;
          trim(l, r, a, high, [l + 0.36 * w, l + 0.73 * w], [a + 0.38, b, a + 3.22, a + 3.62]);
          face(opaque, l + 0.035, r - 0.035, b + 0.03, a + 3.19, -0.104);
          face(brick, l, r, high, rows[i + 2][0]);
          continue;
        }
        if (i < 5) face(brick, l, r, b, a + 3.22);
        const w = r - l,
          wide = w > 1.46,
          x = l + w * (data.upper.length % 2 ? 0.35 : 0.65);
        const col = wide ? [l + 0.32 * w, l + 0.67 * w] : [x];
        cut(l, r, a, b);
        frame(l, r, a, b, col, [], 0, 0.06);
        const left = wide || x > l + 0.5 * w ? l : x,
          right = wide || x < l + 0.5 * w ? r : x;
        face(metal, left, right, a + 0.299, a + 0.365, -0.038);
        face(metal, l - 0.032, r + 0.032, a - 0.047, a + 0.01, 0.051);
        quad(
          metal,
          [l - 0.032, a + 0.01, 0.051],
          [r + 0.032, a + 0.01, 0.051],
          [r + 0.032, a + 0.01, -0.127],
          [l - 0.032, a + 0.01, -0.127],
        );
        const seed = (i * 17 + data.upper.length * 29) % 13;
        if (seed < 6)
          face(
            seed < 3 ? "B_Blind" : "B_Linen",
            l + 0.04,
            r - 0.04,
            a + 0.35 + seed * 0.217,
            b - 0.025,
            -0.2,
          );
      }
    }
    face(brick, last, hi, 42.255, 60.135);
  } else {
    // The covered route is separate from both entrance doors. Street-frame
    // geometry is converted into the local coordinates used by this batch.
    const xyz = ([u, v, h]) => [u - origin, h, inner(u) - v];
    const plane = (m, ...pts) => quad(m, ...pts.map(xyz));
    const back = (u) => 9.760231 + (u + 23.160454) * 0.0039526;
    const l = -22.32,
      r = -15.96,
      low = 34.8,
      head = 39.01;
    const panel = (m, a, b, z, t, v) =>
      plane(m, [a, v(a), z], [b, v(b), z], [b, v(b), t], [a, v(a), t]);
    const front = () => 6.1;
    panel(terra, -23.5, l, 30, 40.69, front);
    panel(terra, r, -14.7, 30, 40.69, front);
    panel(terra, l, r, head, 40.69, front);
    panel(masonry, -23.160454, l, 30, 40.69, back);
    panel(masonry, r, -14.01583, 30, 40.69, back);
    panel(masonry, l, r, head, 40.69, back);
    for (const z of [35.84, 36.46, 37.08, 37.7, 38.32, 38.94]) {
      panel(steel, -23.5, l, z, z + 0.009, () => 6.096);
      panel(steel, r, -14.7, z, z + 0.009, () => 6.096);
    }
    panel(pearl, l - 0.11, r + 0.11, head, head + 0.34, () => 6.01);
    for (let i = 0; i <= 6; i++) {
      const u = l + ((r - l) * i) / 6;
      panel(steel, u - 0.009, u + 0.009, head, head + 0.34, () => 6.006);
    }
    for (let j = 0; j < 3; j++) {
      const a = l + ((r - l) * j) / 3,
        b = a + (r - l) / 3;
      plane("Soffit", [a, 6.01, head], [a, back(a), head], [b, back(b), head], [b, 6.01, head]);
      plane(
        seal,
        [a, 6.01, head - 0.004],
        [a, back(a), head - 0.004],
        [a + 0.015, back(a), head - 0.004],
        [a + 0.015, 6.01, head - 0.004],
      );
      for (const v of [6.58, 8.02, 9.28]) {
        const u = (a + b) / 2,
          rad = 0.074;
        plane(
          "B_Lamp",
          [u - rad, v - rad, head - 0.015],
          [u - rad, v + rad, head - 0.015],
          [u + rad, v + rad, head - 0.015],
          [u + rad, v - rad, head - 0.015],
        );
      }
    }
    for (const [u, f] of [
      [l, 1],
      [r, -1],
    ]) {
      const side = (m, a, b, z, t, d = 0) =>
        plane(m, [u + f * d, a, z], [u + f * d, b, z], [u + f * d, b, t], [u + f * d, a, t]);
      side(terra, 6.1, 6.42, 30, head);
      side(terra, 8.94, back(u), 30, head);
      side(terra, 6.42, 8.94, 38.34, head);
      for (const z of [35.84, 36.46, 37.08, 37.7, 38.32, 38.94]) {
        side(steel, 6.11, 6.42, z, z + 0.009, 0.004);
        side(steel, 8.94, back(u), z, z + 0.009, 0.004);
      }
      side(dark, 6.41, 8.95, low, 38.35, -0.085);
      side("B_ShopGlass", 6.42, 8.94, low, 38.34, -0.024);
      for (const x of [6.42, 6.92, 7.59, 8.3, 8.94])
        side(metal, x - 0.037, x + 0.037, low, 38.34, 0.006);
      for (const z of [36.2, 37.51, 38.3]) side(metal, 6.41, 8.95, z - 0.035, z + 0.035, 0.01);
      for (const x of [7.49, 7.69]) {
        side(steel, x - 0.018, x + 0.018, 35.88, 36.37, 0.073);
        for (const h of [35.91, 36.31])
          plane(
            steel,
            [u + f * 0.073, x, h],
            [u + f * 0.073, x, h + 0.03],
            [u - f * 0.025, x, h + 0.03],
            [u - f * 0.025, x, h],
          );
      }
      side("RUL_B_Plinth", 6.11, 6.42, 34.75, 35.32, 0.012);
      side("RUL_B_Plinth", 8.94, back(u), 34.75, 35.32, 0.012);
    }

    // The photograph only establishes the lower portion of the next tier.
    face(brick, -3.87, -2.02, 42.25, 44.04, 0.005);
    solid(terra, -3.39, -2.08, 42.214, 44.067, 0.08, -0.034);
    solid(pearl, -2.08, -1.74, 42.214, 44.067, 0.093, -0.034);
    solid(reveal, -1.74, 1.74, 42.214, 44.067, 0.028, -0.09);
    face(glass, -1.74, 1.74, 42.255, 44.035, 0.071);
    frame(-1.74, 1.74, 42.255, 44.035, [-0.74, 0.74], [], 0.175);
    solid(metal, -1.78, 1.78, 42.195, 42.262, 0.19, -0.012);
  }

  meshes[id] = Object.fromEntries(batches);
}
elevation(true);
elevation(false);
for (const id of ["Parking", "Court"]) {
  const e = report.elevations[id],
    ref = source.elevations[id];
  for (const key of ["origin", "main", "windows", "service", "upper", "bounds", "wallV"])
    assert.deepEqual(e[key], ref[key]);
}
write(".work/quads.json", JSON.stringify(meshes));
write("geometry.json", JSON.stringify(report, null, 2) + "\n");
