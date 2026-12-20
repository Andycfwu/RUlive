import test from "node:test";
import assert from "node:assert/strict";
import { atStop, patch, applyPatch } from "../core/patch.ts";
import { fixture } from "../scripts/load-profile.mjs";
test("patch reconstructs a stop board including repeated calls, changed metadata, reordering, and removals", () => {
  const base = atStop({ ...fixture(1000).arrivals, now: 1000 }, "10000");
  const next = atStop({ ...fixture(1015).arrivals, now: 1015 }, "10000");
  assert.ok(next.arrivals.every((r) => r.stop === "10000"));
  next.arrivals.reverse();
  next.arrivals.shift();
  next.arrivals.push({ ...next.arrivals[1], at: 5000 });
  next.arrivals[0].label = "changed";
  const delta = patch(base, next);
  assert.deepEqual(applyPatch(base, JSON.parse(JSON.stringify(delta))), next);
  assert.ok(JSON.stringify(delta).length < JSON.stringify(next).length / 4);
  assert.throws(() => applyPatch(null, delta));
  assert.throws(() => applyPatch({ ...base, timestamp: 999 }, delta));
  assert.throws(() => applyPatch(base, { ...delta, rows: [[999, 1, 2]] }));
  assert.deepEqual(
    applyPatch(base, patch(base, { ...next, arrivals: [] })).arrivals,
    [],
  );
});
