import test from "node:test";
import assert from "node:assert/strict";
import { connect, departures, journeys } from "../core/journey.ts";
import { alignShape, section, walkingCues } from "../core/directions.ts";
import { WalkRouter } from "../core/walking.ts";
function run(route, ...calls) {
  return {
    route,
    id: route,
    date: "20261218",
    pattern: 0,
    calls: calls.map(([stop, board, changes], order) => ({
      stop,
      order,
      board,
      arrival: board,
      basis: "scheduled",
      pickup: true,
      drop: true,
      ...changes,
    })),
  };
}
const single = (a, b, before = 0, after = 0) => ({
  inbound: new Map([[a, { seconds: before }]]),
  outbound: new Map([[b, { seconds: after }]]),
});
test("catchability reserves the approach and one minute, lists an alternative and omits the terminal", () => {
  const service = {
    runs: [
      run("LX", [0, 105], [1, 200]),
      run("LX", [0, 170], [1, 270]),
      run("B", [0, 75], [2, 180]),
    ],
  };
  const { inbound } = single(0, 1, 110);
  const [item] = departures(service, inbound, 0, "LX");
  assert.equal(item.next.slack, -5);
  assert.equal(item.feasible.slack, 60);
  assert.equal(departures(service, single(1, 2).inbound, 0, "LX").length, 0);
  assert.equal(departures(service, new Map(), 0).length, 0);
});
test("compare access walks, transfers, direct service and walking, both depart-now and arrive-by", () => {
  const service = {
    runs: [
      run("LX", [0, 200], [1, 350]),
      run("B", [1, 469], [2, 550]),
      run("C", [1, 470], [2, 600]),
      run("D", [0, 300], [2, 700]),
    ],
  };
  const paths = single(0, 2, 100, 50);
  const soon = journeys(service, paths, 0, 800);
  assert.deepEqual(
    soon.best.legs.map((l) => l.run.route),
    ["LX", "C"],
  );
  assert.equal(soon.best.leave, 40);
  assert.equal(soon.best.arrive, 650);
  assert.equal(journeys(service, paths, 0, 649).best, undefined);
  assert.equal(journeys(service, paths, 0, 800, true).best.leave, 140);
  assert.equal(
    journeys(service, { ...paths, direct: { seconds: 550 } }, 0, 800).best.legs
      .length,
    0,
  );
  assert.equal(
    journeys(service, { ...paths, direct: { seconds: 550 } }, 0, 800, true).best
      .leave,
    250,
  );
});
test("respect stop order, transfer IDs, pickup, drop-off, time and missing approach data", () => {
  const paths = single(0, 2);
  const service = {
    runs: [
      run("B", [0, 59], [2, 100]),
      run("F", [2, 150], [0, 200]),
      run("A", [0, 200, { pickup: false }], [2, 300]),
      run("H", [0, 240], [2, 360, { drop: false }]),
      run("L", [0, 180], [1, 200]),
      run("X", [3, 401], [2, 510]),
    ],
  };
  assert.equal(journeys(service, paths, 0, 600).best, undefined);
  assert.equal(
    connect(undefined, [], { stop: 0 }, { stop: 1 }).outbound.get(1).seconds,
    0,
  );
  const gps = connect(
    undefined,
    [],
    { anchor: { point: [-74.45, 40.5], accuracy: 5 } },
    { stop: 1 },
  );
  assert.equal(gps.inbound.size, 0);
  assert.equal(gps.direct, undefined);
});
test("no shortcuts between one-way paths and no loss of endpoint allowances for a shared node", () => {
  const points = [
    [-74.45, 40.5],
    [-74.4498, 40.5],
    [-74.4497, 40.5],
  ];
  const router = new WalkRouter({
    schema: 1,
    source: {},
    points,
    edges: [0, 1, 16000, 0, 1, 2, 10000, 0],
    stops: {},
    buildings: [],
  });
  const platforms = points.map((point, node) => ({ point, gap: 3, node }));
  const dest = { anchor: { ...platforms[2], gap: 11 } };
  const result = connect(router, platforms, { anchor: platforms[0] }, dest);
  assert.equal(result.direct.walk.endGap, 11);
  assert.equal(result.inbound.get(2).walk.endGap, 3);
  assert.equal(result.outbound.get(1).walk.startGap, 3);
  assert.equal(result.outbound.get(1).walk.endGap, 11);
  assert.equal(result.direct.seconds, result.direct.walk.seconds + 14);
  const reverse = connect(router, platforms, dest, { anchor: platforms[0] });
  assert.equal(reverse.direct, undefined);
  assert.equal(reverse.outbound.has(1), false);
});
test("align repeated terminals in order and use only the traversed piece of the shape", () => {
  const a = [-74.45, 40.5],
    b = [-74.449, 40.5],
    c = [-74.448, 40.5];
  const line = [a, b, c, b, a];
  const cuts = alignShape(line, [a, b, c, b, a]);
  assert.deepEqual(
    cuts.map((c) => c.position),
    [0, 1, 2, 3, 4],
  );
  assert.deepEqual(section(line, cuts[2], cuts[4]), [c, b, a]);
  assert.equal(alignShape(line, [a, [-74.4, 40.5]]), undefined);
  assert.throws(() => section(line, cuts[2], cuts[1]));
});
test("walking cues preserve turns, stairs and consecutive mapped crossing segments", () => {
  const points = [
    [-74.45, 40.5],
    [-74.45, 40.501],
    [-74.449, 40.501],
    [-74.4489, 40.501],
    [-74.4488, 40.501],
    [-74.4487, 40.501],
  ];
  const cues = walkingCues({ points, segments: [0, 0, 4, 4, 2] });
  assert.deepEqual(
    cues.map((x) => x.action),
    [
      "Head north",
      "Turn right · east",
      "Use the mapped crossing",
      "Take the steps",
    ],
  );
});

test("two-round optimizer agrees with exhaustive one-transfer search in 200 small services", () => {
  let seed = 4781;
  const random = (n) => {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed % n;
  };
  for (let trial = 0; trial < 200; trial++) {
    const runs = Array.from({ length: 7 }, (_, i) => {
      let t = random(700);
      return run(
        "r" + i,
        ...Array.from({ length: 4 }, () => {
          t += random(120) + 1;
          return [random(5), t, { pickup: random(9) > 0, drop: random(9) > 0 }];
        }),
      );
    });
    const access = () =>
      new Map(
        Array.from({ length: 2 }, () => [random(5), { seconds: random(90) }]),
      );
    const paths = { inbound: access(), outbound: access() };
    const segments = [];
    for (const r of runs)
      for (const a of r.calls)
        for (const b of r.calls) {
          if (a.pickup && b.drop && b.order > a.order && a.stop !== b.stop)
            segments.push({ r, a, b });
        }
    const options = [];
    for (const first of segments) {
      const leave =
        first.a.board -
        60 -
        (paths.inbound.get(first.a.stop)?.seconds ?? Infinity);
      if (leave < 0) continue;
      for (const second of [first, ...segments]) {
        if (
          first !== second &&
          (second.r === first.r ||
            first.b.stop !== second.a.stop ||
            first.a.stop === second.b.stop ||
            first.b.arrival + 120 > second.a.board)
        )
          continue;
        const arrive =
          second.b.arrival +
          (paths.outbound.get(second.b.stop)?.seconds ?? Infinity);
        if (arrive <= 1000) options.push({ leave, arrive });
      }
    }
    for (const arriveBy of [true, false]) {
      const best = journeys({ runs }, paths, 0, 1000, arriveBy).best;
      const metric = arriveBy ? "leave" : "arrive";
      options.sort((a, b) => (arriveBy ? -1 : 1) * (a[metric] - b[metric]));
      assert.equal(
        best?.[metric],
        options[0]?.[metric],
        "trial " + trial + " " + metric,
      );
    }
  }
});

test("retain a local door and only use its independent outdoor approach on a different connected walk", () => {
  const points = [
    [-74.45, 40.5],
    [-74.45, 40.5001],
    [-74.4499, 40.5],
    [-74.4498, 40.5],
  ];
  const router = new WalkRouter({
    schema: 1,
    source: {},
    points,
    edges: [0, 1, 11000, 1, 2, 3, 9000, 1],
    stops: {},
    buildings: [],
  });
  const point = (node) => ({ node, point: points[node], gap: 0 });
  const building = {
    anchor: { ...point(0), alternate: { ...point(2), gap: 9 } },
  };
  const platform = point(3);
  const local = connect(router, [platform], building, { anchor: point(1) });
  assert.deepEqual(local.direct.walk.points, points.slice(0, 2));
  assert.equal(local.direct.walk.alternateStart, false);
  assert.deepEqual(local.inbound.get(0).walk.points, points.slice(2));
  assert.equal(local.inbound.get(0).walk.alternateStart, true);
  const other = connect(
    router,
    [platform],
    { stop: 0, anchor: platform },
    building,
  );
  assert.deepEqual(other.direct.walk.points, points.slice(2).reverse());
  assert.equal(other.direct.walk.alternateEnd, true);
  assert.equal(other.direct.walk.endGap, 9);
  assert.deepEqual(
    other.outbound.get(0).walk.points,
    points.slice(2).reverse(),
  );
});
