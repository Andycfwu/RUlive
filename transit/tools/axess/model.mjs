import * as T from "three";
import {
  mergeGeometries,
  mergeVertices,
} from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { W, H, skirt, profile, paint, panels } from "./paint.mjs";

export function fleetPaint(
  number,
  route,
  compact,
  variant = "axess",
  resolution = compact ? 1024 : 2048,
) {
  const atlas = new T.CanvasTexture(paint(number, route, variant, resolution));
  atlas.colorSpace = T.SRGBColorSpace;
  const silver = variant === "xd40-silver";
  const body = new T.MeshStandardMaterial({
    map: atlas,
    roughness: silver ? 0.37 : 0.54,
    metalness: silver ? 0.08 : 0,
  });
  body.name = "FleetPaint";
  return body;
}

// Standalone GLB and orbit viewer entry. The map builds the reusable geometry
// and short-lived paint separately so neither a number nor a sign can leak.
export function axess(
  number = "2742",
  route = "LX",
  compact = false,
  variant = "axess",
) {
  const bus = coach(
    variant,
    compact,
    fleetPaint(number, route, compact, variant),
  );
  Object.assign(bus.userData, { reference: number, display: route, variant });
  return bus;
}

// Local coordinates are metres, Y up, front at -Z and road contact at zero.
export function coach(variant, compact = true, body = undefined) {
  const { L, axles, family, rake, corner } = profile(variant);
  const ev = variant === "electric",
    diesel = variant === "diesel";
  const xd = variant.startsWith("xd40"),
    short = variant.startsWith("shuttle");
  const root = new T.Group();
  root.name = family;
  root.userData = {
    assignment: "illustrative",
    front: "-Z",
    units: "m",
    length: L,
  };
  const trim = new T.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.52,
    metalness: 0.18,
  });
  trim.name = "Hardware";
  const pos = [],
    uv = [],
    idx = [];
  function surface(name, cols, rows, point) {
    const [x, y, w, h] = panels[name],
      base = pos.length / 3;
    for (const b of rows)
      for (const a of cols) {
        const [X, Y, Z, U, V] = point(a, b);
        pos.push(X, Y, Z - L / 2);
        uv.push((x + w * U) / 2048, 1 - (y + h * V) / 2048);
      }
    for (let j = 1; j < rows.length; j++)
      for (let i = 1; i < cols.length; i++) {
        const a = base + (j - 1) * cols.length + i - 1,
          b = a + cols.length;
        if (name === "roof") idx.push(a, b, a + 1, a + 1, b, b + 1);
        else idx.push(a, a + 1, b, a + 1, b + 1, b);
      }
  }
  const steps = (n, f = (i) => i) =>
    Array.from({ length: n + 1 }, (_, i) => f(i / n));
  const half = W / 2;
  const nose = (y) => rake * Math.max(0, (y - 1.16) / (H - 1.16));
  const rows = [skirt, 1.16, 1.35, 2.48, H - 0.08, H];
  const frontZ = (x, y) => nose(y) + corner * (x / half) ** 4;
  const sideX = (y) => half - Math.max(0, y - H + 0.08) * 0.77;
  const top = sideX(H);
  for (const s of [-1, 1]) {
    // Cut real recesses in the skirt. The hardware behind the cutouts is inset.
    const along = [
      corner,
      ...axles.flatMap((z) =>
        steps(20, (t) => z - 0.568 * Math.cos(t * Math.PI)),
      ),
      L,
    ];
    surface(
      s < 0 ? "left" : "right",
      s < 0 ? along : along.reverse(),
      rows,
      (z, y) => {
        const d = Math.min(...axles.map((k) => Math.abs(z - k)));
        const Y =
          y === skirt && d < 0.568 ? 0.5 + Math.sqrt(0.568 ** 2 - d ** 2) : y;
        const Z = z === corner ? z + nose(Y) : z;
        return [
          s * sideX(Y),
          Y,
          Z,
          s < 0 ? Z / L : 1 - Z / L,
          (H - Y) / (H - skirt),
        ];
      },
    );
  }
  const across = steps(16, (t) => t * 2 - 1);
  surface("front", across.slice().reverse(), rows, (a, y) => [
    a * sideX(y),
    y,
    frontZ(a * half, y),
    (1 - a) / 2,
    (H - y) / (H - skirt),
  ]);
  surface("back", across, rows, (a, y) => [
    a * sideX(y),
    y,
    L,
    (1 + a) / 2,
    (H - y) / (H - skirt),
  ]);
  surface("roof", across, [0, 1], (a, b) => [
    a * top,
    H,
    b ? L : frontZ(a * half, H),
    b,
    (a + 1) / 2,
  ]);
  // Decals on both raised battery rail faces use the same atlas as the body.
  if (ev)
    for (const side of [-1, 1]) {
      const start = 0.81,
        end = L - 0.65;
      surface(
        "battery",
        side < 0 ? [start, end] : [end, start],
        [H + 0.014, H + 0.438],
        (z, y) => [
          side * 1.204,
          y,
          z,
          side < 0 ? (z - start) / (end - start) : (end - z) / (end - start),
          1 - (y - H - 0.014) / 0.424,
        ],
      );
    }
  const geo = new T.BufferGeometry();
  geo.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
  geo.setAttribute("uv", new T.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  const shell = new T.Mesh(geo, body ?? trim);
  shell.name = "Coachwork";
  root.add(shell);
  const black = 0x171a20,
    steel = 0xa2aebb,
    rim = 0xced4d8,
    white = 0xe7ebef,
    amber = 0xff8817;
  let parts = [];
  function part(g, col, x, y, z) {
    g.deleteAttribute("uv");
    g.translate(x, y, z);
    const a = [],
      color = new T.Color(col);
    for (let i = 0; i < g.attributes.position.count; i++)
      a.push(...color.toArray());
    g.setAttribute("color", new T.Float32BufferAttribute(a, 3));
    parts.push(
      g.index
        ? g
        : g.setIndex(Array.from({ length: a.length / 3 }, (_, i) => i)),
    );
  }
  function group(name) {
    const mesh = new T.Mesh(mergeVertices(mergeGeometries(parts)), trim);
    parts = [];
    mesh.name = name;
    return mesh;
  }
  const box = (x, y, z, w, h, d, col, r = 0) =>
    part(
      r ? new RoundedBoxGeometry(w, h, d, 1, r) : new T.BoxGeometry(w, h, d),
      col,
      x,
      y,
      z,
    );
  function disc(x, y, z, r, d, col, axis = "x", n = 16) {
    const g = new T.CylinderGeometry(r, r, d, n);
    if (axis === "x") g.rotateZ(Math.PI / 2);
    if (axis === "z") g.rotateX(Math.PI / 2);
    part(g, col, x, y, z);
  }
  function bar(a, b, r, col) {
    const A = new T.Vector3(...a),
      B = new T.Vector3(...b),
      mid = A.clone().lerp(B, 0.5);
    const g = new T.CylinderGeometry(r, r, A.distanceTo(B), 7);
    g.applyQuaternion(
      new T.Quaternion().setFromUnitVectors(
        new T.Vector3(0, 1, 0),
        B.sub(A).normalize(),
      ),
    );
    part(g, col, ...mid.toArray());
  }
  box(0, 0.48, L / 2, 1.74, 0.46, L - 0.23, black);
  // Close the lower body between the wheel wells, keeping the tires visible.
  for (const [start, end] of [
    [0.14, axles[0] - 0.568],
    [axles[0] + 0.568, axles[1] - 0.568],
    [axles[1] + 0.568, L - 0.03],
  ])
    box(0, 0.372, (start + end) / 2, W - 0.015, 0.11, end - start, black);
  for (const axle of axles) disc(0, 0.505, axle, 0.481, 2.24, black, "x", 32);
  box(0, 0.415, 0, 2.58, 0.244, 0.3, black, 0.05);
  box(0, 0.425, L, 2.58, 0.24, 0.22, black, 0.045);
  const rack = variant === "xd40-silver" ? black : steel;
  const fanBase = ev
    ? H + 0.56
    : diesel
      ? H + 0.203
      : xd
        ? H + 0.33
        : short
          ? H + 0.27
          : 3.251;
  const fans = ev
    ? [8.25, 9.18]
    : diesel
      ? [8.26, 9.18, 10.1]
      : xd
        ? [2.05, 3.01, 3.97]
        : short
          ? [2.26, 3.19]
          : [3.56, 4.58, 5.58];
  if (ev) {
    // One long battery fairing, inset pack covers, rear heat exchanger. No tailpipe.
    box(0, H + 0.215, L / 2, 2.4, 0.5, L - 0.45, white, 0.19);
    box(0, H + 0.445, 4.18, 1.85, 0.078, 5.55, 0xc3ccd3, 0.035);
    for (let i = 0; i < 4; i++) {
      const z = 2.14 + 1.35 * i;
      box(0, H + 0.475, z, 1.79, 0.082, 1.3, white, 0.04);
      for (const sign of [-1, 1])
        box(sign * 0.8, H + 0.522, z, 0.03, 0.012, 0.98, 0xbfc9d2);
    }
    box(0, H + 0.486, 8.7, 1.96, 0.148, 2.48, white, 0.07);
    for (let i = 0; i < 7; i++)
      box(0, H + 0.469, 10.33 + i * 0.078, 1.47, 0.018, 0.039, steel);
  } else if (xd) {
    box(0, H + 0.111, 5.6, 2.28, 0.29, 10.15, white, 0.14);
    box(0, H + 0.251, 3.11, 1.94, 0.158, 3.99, white, 0.074);
    for (const z of [6.31, 8.92])
      box(0, H + 0.28, z, 0.88, 0.071, 0.65, 0xd1d8df, 0.03);
  } else if (diesel) {
    box(0, H + 0.074, 9.17, 1.92, 0.258, 3.64, white, 0.127);
  } else if (short) {
    box(0, H + 0.113, 2.8, 1.94, 0.314, 2.94, white, 0.145);
  } else box(0, 3.1, 4.47, 1.94, 0.3024, 3.71, white, 0.145);
  for (const s of [-1, 1]) {
    for (const z of fans) {
      disc(s * 0.463, fanBase, z, 0.362, 0.02, steel, "y", 24);
      disc(s * 0.463, fanBase + 0.014, z, 0.304, 0.013, 0x495360, "y", 24);
      if (!compact)
        for (let i = -3; i <= 3; i++)
          box(
            s * 0.463 + i * 0.075,
            fanBase + 0.023,
            z,
            0.014,
            0.009,
            2 * Math.sqrt(0.09 - (i * 0.075) ** 2),
            steel,
          );
    }
    if (diesel) {
      box(s * 1.05, 0.765, 0.012, 0.46, 0.15, 0.102, steel, 0.026);
      for (const x of [0.9, 1.04, 1.184]) {
        box(x * s, 0.765, -0.043, 0.122, 0.104, 0.021, black);
        box(
          x * s,
          0.765,
          -0.057,
          0.109,
          0.089,
          0.015,
          x > 1.1 ? amber : 0xf0f6fc,
        );
      }
    } else
      for (const [x, y, r, col] of ev
        ? [
            [1.141, 0.625, 0.05, amber],
            [1.126, 0.814, 0.06, 0xf2f6ff],
            [0.975, 0.765, 0.057, steel],
          ]
        : xd
          ? [
              [1.107, 0.857, 0.048, 0xf2f6ff],
              [0.99, 0.82, 0.046, 0xe0e7ef],
              [0.876, 0.78, 0.041, 0xffffff],
            ]
          : [
              [1.127, 0.994, 0.068, amber],
              [1.136, 0.78, 0.073, 0xf2f6ff],
              [0.965, 0.78, 0.065, steel],
            ]) {
        const z = frontZ(x, y);
        disc(x * s, y, z + 0.012, r + 0.016, 0.09, steel, "z");
        disc(x * s, y, z - 0.033, r + 0.006, 0.012, black, "z");
        disc(x * s, y, z - 0.042, r, 0.009, col, "z");
      }
    for (let i = 0; i < 3; i++)
      disc(
        1.11 * s,
        0.74 + i * 0.18,
        L + 0.01,
        0.068,
        0.033,
        i === 2 ? amber : 0x981126,
        "z",
      );
    for (const z of [frontZ(1.04, 2.923) - 0.005, L + 0.014])
      box(s * 1.04, 2.923, z, 0.103, 0.033, 0.042, amber);
    // Short driver mirror and longer curb-side arm.
    const f = s === 1 ? -0.32 : 0.07;
    bar(
      [s * 1.26, 2.55, corner + rake + 0.078],
      [s * 1.53, 2.46, f],
      0.029,
      black,
    );
    bar([s * 1.53, 2.46, f], [s * 1.53, 2.05, f], 0.026, black);
    box(s * 1.53, 1.936, f, 0.176, 0.385, 0.116, black, 0.046);
    box(s * 1.53, 1.936, f + 0.06, 0.14, 0.34, 0.013, steel);
    bar([s * 0.14, 1.192, 0.016], [s * 0.83, 1.285, -0.035], 0.019, black);
    bar([s * 0.27, 1.28, -0.038], [s * 0.96, 1.313, 0.0], 0.017, black);
    bar([s * 0.67, 0.43, -0.186], [s * 0.67, 1.105, -0.207], 0.019, rack);
    bar([s * 0.53, 0.52, -0.19], [s * 0.53, 0.796, -0.2], 0.015, rack);
    bar([s * 0.53, 0.44, -0.1], [s * 0.53, 0.54, -0.2], 0.032, black);
    bar([s * 0.53, 0.8, -0.2], [s * 0.32, 1.1, -0.21], 0.014, rack);
    bar([s * 0.67, 1.1, -0.21], [s * 0.67, 1.02, -0.32], 0.017, rack);
    bar([s * 0.67, 1.02, -0.32], [s * 0.38, 1.02, -0.32], 0.017, rack);
  }
  for (const y of [0.541, 0.809, 1.1])
    bar([-0.68, y, -0.209], [0.68, y, -0.209], 0.019, rack);
  for (const x of [-0.26, 0, 0.26])
    box(x, 2.924, frontZ(x, 2.924) - 0.005, 0.093, 0.038, 0.035, amber);
  if (!ev && !xd) {
    const hatches = short ? [6.4] : diesel ? [2.14, 5.68] : [1.72, 8.73];
    for (const z of hatches)
      box(0, H + 0.046, z, 0.92, 0.105, 0.73, white, 0.05);
  }
  if (!ev) {
    disc(-0.87, 3.04, L - 0.42, 0.074, 0.245, steel, "y");
    if (diesel) {
      disc(-0.87, 3.145, L - 0.27, 0.074, 0.35, steel, "z");
      disc(-0.87, 3.145, L - 0.09, 0.057, 0.018, black, "z");
    } else disc(-0.87, 3.165, L - 0.42, 0.062, 0.01, black, "y");
  }
  const fittings = group("Fittings");
  fittings.position.z = -L / 2;
  root.add(fittings);
  for (const [i, z] of axles.entries()) {
    disc(0, 0, 0, 0.502, 0.295, black, "x", 32);
    disc(0.145, 0, 0, 0.409, 0.022, 0x27282c, "x", 32);
    disc(0.161, 0, 0, 0.31, 0.033, rim, "x", 32);
    disc(0.18, 0, 0, 0.27, 0.018, steel, "x", 24);
    disc(0.2, 0, 0, i ? 0.146 : 0.103, 0.06, rim);
    for (let j = 0; j < 10; j++) {
      const a = (j * Math.PI) / 5;
      for (const [r, x, c, size] of [
        [0.226, 0.191, black, 0.031],
        [0.129, 0.206, 0x767d86, 0.015],
      ]) {
        if (compact && r < 0.2) continue;
        disc(
          x,
          r * Math.sin(a),
          r * Math.cos(a),
          size,
          0.011,
          c,
          "x",
          compact ? 5 : 8,
        );
      }
    }
    const wheel = group(i ? "RearRight" : "FrontRight");
    wheel.position.set(1.077, 0.502, z - L / 2);
    root.add(wheel);
    const left = wheel.clone();
    left.rotation.y = Math.PI;
    left.position.x *= -1;
    left.name = wheel.name.replace("Right", "Left");
    root.add(left);
  }
  return root;
}
