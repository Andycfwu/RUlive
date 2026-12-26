import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import {
  anchor,
  cameraResolution,
  decodeLandmarks,
  detailBudget,
  detailOrder,
  nearLivingston,
  readLandmarks,
} from "../app/landmarks.ts";
import { splitFootprints, replaceRelief } from "../app/landmarkRelief.ts";

test("coverage follows the map regardless of route, campus filter or location permission", () => {
  for (const [lng, lat] of [
    anchor,
    [-74.4385261, 40.5250647],
    [-74.4406685, 40.5233024],
    [-74.43493, 40.521793],
  ])
    assert.ok(nearLivingston({ lng, lat }));
  for (const [lng, lat] of [
    [-74.4565, 40.497],
    [-74.459, 40.528],
    [-74.444, 40.484],
    [0, 0],
  ])
    assert.ok(!nearLivingston({ lng, lat }));
});

test("facades honor zoom hysteresis, the direction of travel, distance and slot limits", () => {
  const blocks = [-120, 0, 120].map((x, id) => ({
    id,
    bounds: { left: x - 10, right: x + 10, top: -20, bottom: 20 },
    resident: false,
  }));
  const order = (zoom, heading = undefined, slots = 2, x = 0) =>
    detailOrder(blocks, x, 0, zoom, heading, slots);
  assert.deepEqual(order(17), []);
  assert.deepEqual(order(18), [1]);
  assert.deepEqual(order(19, Math.PI / 2), [1, 2]);
  assert.deepEqual(order(19, -Math.PI / 2), [1, 0]);
  assert.deepEqual(order(19, -Math.PI / 2, 1), [1]);
  assert.deepEqual(order(19, undefined, 0), []);
  blocks[1].resident = true;
  assert.deepEqual(order(17.8), [1]);
  assert.deepEqual(order(17.55), []);
  assert.deepEqual(order(19, undefined, 3, 400), []);
});

test("low-memory, save-data and sustained slow-frame paths shed detail without penalizing idle time", () => {
  assert.equal(detailBudget(8, 8, true)(0), 0);
  assert.equal(detailBudget(2, undefined, false)(0), 1);
  assert.equal(detailBudget(8, 4, false)(0), 2);
  const sample = detailBudget(8, undefined, false);
  let now = 0;
  for (let i = 0; i < 100; i++) assert.equal(sample((now += 900)), 3);
  for (let i = 0; i < 23; i++) assert.equal(sample((now += 42)), 3);
  assert.equal(sample((now += 42)), 2);
  for (let i = 0; i < 90; i++) sample((now += 45));
  assert.equal(sample((now += 1)), 0);
});

const rectangle = (x = 0) => [
  [
    [x, 0],
    [x, 8],
    [x + 10, 8],
    [x + 10, 0],
    [x, 0],
  ],
];
const masks = [{ left: -0.2, top: -0.3, right: 10.2, bottom: 8.3 }];

test("matching a building in a merged vector tile preserves unrelated buildings and holes", () => {
  const neighbor = [...rectangle(20), ...rectangle(22)];
  assert.deepEqual(
    splitFootprints(
      { type: "MultiPolygon", coordinates: [rectangle(), neighbor] },
      masks,
    ),
    [neighbor],
  );
  assert.deepEqual(
    splitFootprints({ type: "Polygon", coordinates: rectangle() }, masks),
    [],
  );
  assert.equal(
    splitFootprints({ type: "Polygon", coordinates: rectangle(9) }, masks),
    undefined,
  );
});

test("relief follows tiles that arrive after a theme change, then restores feature state on exit", (t) => {
  let pending;

  const state = new Map(),
    layers = new Set(["building-relief"]),
    sources = new Map([["tiles", {}]]);
  const previousRAF = globalThis.requestAnimationFrame,
    previousCancel = globalThis.cancelAnimationFrame;
  globalThis.requestAnimationFrame = (f) => {
    pending = f;
    return 1;
  };
  globalThis.cancelAnimationFrame = () => {
    pending = null;
  };
  t.after(() => {
    globalThis.requestAnimationFrame = previousRAF;
    globalThis.cancelAnimationFrame = previousCancel;
  });
  let notify,
    rows = [];
  const map = {
    on(name, cb) {
      notify = cb;
    },
    off(name, cb) {
      assert.equal(cb, notify);
      notify = null;
    },
    getSource: (id) => sources.get(id),
    getLayer: (id) => layers.has(id),
    querySourceFeatures: () => rows,
    addSource: (id, obj) => sources.set(id, obj),
    addLayer: (l) => layers.add(l.id),
    removeSource: (id) => sources.delete(id),
    removeLayer: (id) => layers.delete(id),
    setFeatureState: (f, v) => state.set(f.id, v),
    removeFeatureState: (f) => state.delete(f.id),
  };
  const reset = replaceRelief(map, true, masks);
  pending();
  assert.equal(state.size, 0);
  rows = [
    {
      id: 91,
      properties: { render_height: 5 },
      geometry: {
        type: "MultiPolygon",
        coordinates: [rectangle(), rectangle(20)],
      },
    },
  ];
  notify({ sourceId: "tiles", tile: {} });
  pending();
  assert.equal(state.get(91).ruCovered, true);
  assert.deepEqual(
    sources.get("landmark-neighbors").data.features[0].geometry.coordinates,
    [rectangle(20)],
  );
  reset();
  assert.equal(state.size, 0);
  assert.equal(sources.size, 1);
  assert.equal(layers.size, 1);
  assert.equal(notify, null);
});

test("refuse path injection, oversized, incomplete or modified map packs", async () => {
  const hash = (b) =>
    createHash("sha256").update(new Uint8Array(b)).digest("hex");
  await assert.rejects(
    readLandmarks("../raw", new AbortController().signal),
    /name/,
  );
  const body = new ArrayBuffer(12);
  await assert.rejects(decodeLandmarks(body, "0".repeat(64)), /digest/);
  new DataView(body).setUint32(0, 123456, true);
  await assert.rejects(decodeLandmarks(body, hash(body)), /header/);
  await assert.rejects(
    decodeLandmarks(new ArrayBuffer(1_500_001), hash(body)),
    /pack/,
  );
});

test("the orbit camera lowers raster cost once for sustained pressure, never for idle gaps", () => {
  const phone = cameraResolution(375, 3);
  assert.equal(phone.initial, 1.75);
  let t = 0;
  for (let i = 0; i < 50; i++) assert.equal(phone.sample((t += 1000)), 1.75);
  for (let i = 0; i < 19; i++) assert.equal(phone.sample((t += 16)), 1.75);
  assert.equal(phone.sample((t += 130)), 1.75);
  for (let i = 0; i < 19; i++) assert.equal(phone.sample((t += 44)), 1.75);
  assert.equal(phone.sample((t += 44)), 1.5);
  for (let i = 0; i < 60; i++) assert.equal(phone.sample((t += 16)), 1.5);
  for (const [width, native, expected] of [
    [390, 3, 2],
    [320, 1, 1],
    [860, 2, 2],
  ]) {
    const camera = cameraResolution(width, native);
    assert.equal(camera.initial, expected);
    for (let i = 0; i < 30; i++) camera.sample(i * 50);
    assert.equal(camera.sample(1501), width === 390 ? 1.5 : expected);
  }
});
