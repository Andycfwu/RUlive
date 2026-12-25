import * as T from "three";
import {
  mergeGeometries,
  mergeVertices,
} from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { L, W, H, skirt, axles, paint, panels } from "./paint.mjs";

export function fleetPaint(number, route, compact) {
  const artwork = paint(number, route);
  const texture = compact ? document.createElement("canvas") : artwork;
  if (compact) {
    texture.width = texture.height = 1024;
    texture.getContext("2d").drawImage(artwork, 0, 0, 1024, 1024);
  }
  const atlas = new T.CanvasTexture(texture);
  atlas.colorSpace = T.SRGBColorSpace;
  const body = new T.MeshStandardMaterial({ map: atlas, roughness: 0.54 });
  body.name = "FleetPaint";
  return body;
}

// Local coordinates are metres, Y up, front at -Z and road contact at zero.
export function axess(number = "2742", route = "LX", compact = false) {
  const root = new T.Group();
  root.name = "Axess40";
  root.userData = {
    reference: number,
    display: route,
    assignment: "illustrative",
    front: "-Z",
    units: "m",
  };
  const body = fleetPaint(number, route, compact);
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
  const nose = (y) => 0.23 * Math.max(0, (y - 1.16) / (H - 1.16));
  const rows = [skirt, 1.16, 1.35, 2.48, H - 0.08, H];
  const frontZ = (x, y) => nose(y) + 0.13 * (x / half) ** 4;
  const sideX = (y) => half - Math.max(0, y - H + 0.08) * 0.77;
  const top = sideX(H);
  for (const s of [-1, 1]) {
    // Cut real recesses in the skirt. The hardware behind the cutouts is inset.
    const along = [
      0.13,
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
        const Z = z === 0.13 ? z + nose(Y) : z;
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
  const geo = new T.BufferGeometry();
  geo.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
  geo.setAttribute("uv", new T.Float32BufferAttribute(uv, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  const shell = new T.Mesh(geo, body);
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
  box(0, 3.1, 4.47, 1.94, 0.3024, 3.71, white, 0.145);
  for (const s of [-1, 1]) {
    for (const z of [3.56, 4.58, 5.58]) {
      disc(s * 0.463, 3.249, z, 0.362, 0.02, steel, "y", 24);
      disc(s * 0.463, 3.264, z, 0.304, 0.013, 0x495360, "y", 24);
      if (!compact)
        for (let i = -3; i <= 3; i++)
          box(
            s * 0.463 + i * 0.075,
            3.273,
            z,
            0.014,
            0.009,
            2 * Math.sqrt(0.09 - (i * 0.075) ** 2),
            steel,
          );
    }
    for (const [x, y, r, col] of [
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
    for (const z of [0.285, L + 0.014])
      box(s * 1.04, 2.923, z, 0.103, 0.033, 0.042, amber);
    // Short driver mirror and longer curb-side arm.
    const f = s === 1 ? -0.32 : 0.07;
    bar([s * 1.26, 2.55, 0.43], [s * 1.53, 2.46, f], 0.029, black);
    bar([s * 1.53, 2.46, f], [s * 1.53, 2.05, f], 0.026, black);
    box(s * 1.53, 1.936, f, 0.176, 0.385, 0.116, black, 0.046);
    box(s * 1.53, 1.936, f + 0.06, 0.14, 0.34, 0.013, steel);
    bar([s * 0.14, 1.192, 0.016], [s * 0.83, 1.285, -0.035], 0.019, black);
    bar([s * 0.27, 1.28, -0.038], [s * 0.96, 1.313, 0.0], 0.017, black);
    bar([s * 0.67, 0.43, -0.186], [s * 0.67, 1.105, -0.207], 0.019, steel);
    bar([s * 0.53, 0.52, -0.19], [s * 0.53, 0.796, -0.2], 0.015, steel);
    bar([s * 0.53, 0.44, -0.1], [s * 0.53, 0.54, -0.2], 0.032, black);
    bar([s * 0.53, 0.8, -0.2], [s * 0.32, 1.1, -0.21], 0.014, steel);
    bar([s * 0.67, 1.1, -0.21], [s * 0.67, 1.02, -0.32], 0.017, steel);
    bar([s * 0.67, 1.02, -0.32], [s * 0.38, 1.02, -0.32], 0.017, steel);
  }
  for (const y of [0.541, 0.809, 1.1])
    bar([-0.68, y, -0.209], [0.68, y, -0.209], 0.019, steel);
  for (const x of [-0.26, 0, 0.26])
    box(x, 2.924, 0.226, 0.093, 0.038, 0.035, amber);
  for (const z of [1.72, 8.73])
    box(0, H + 0.046, z, 0.92, 0.105, 0.73, white, 0.05);
  disc(-0.87, 3.04, L - 0.42, 0.074, 0.245, steel, "y");
  disc(-0.87, 3.165, L - 0.42, 0.062, 0.01, black, "y");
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
