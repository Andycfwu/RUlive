import test from "node:test";
import assert from "node:assert/strict";
import { current } from "../core/realtime.ts";
import { atStop, patch, applyPatch } from "../core/patch.ts";
import { compactFeed } from "../core/planningFeed.ts";
const row = {
  route: "LX",
  trip: "one",
  pattern: 0,
  stop: "s",
  sequence: 2,
  at: 1040,
  time: 1000,
  id: "secret",
  label: "private",
  serviceDate: "20261218",
};
const notice = {
  kind: "canceled",
  route: "LX",
  trip: "two",
  time: 999,
  pattern: 0,
};
const snapshot = {
  timestamp: 1000,
  arrivals: [row, { ...row, stop: "x" }, { ...row, at: 6401 }],
  notices: [notice],
};
test("only publish scoped predictions on rider streams and preserve changed call identity", () => {
  const full = current("arrivals", snapshot, 1000);
  const before = atStop(full, "s");
  assert.equal(before.notices, undefined);
  assert.deepEqual(atStop(full, null).notices, [notice]);
  const after = {
    ...before,
    timestamp: 1010,
    arrivals: [
      { ...row, sequence: 3 },
      { ...row, serviceDate: "20261219" },
    ],
  };
  assert.deepEqual(applyPatch(before, patch(before, after)), after);
  assert.deepEqual(current("arrivals", snapshot, 1089).notices, []);
});
test("planning snapshot omits fleet identity, unknown stops, past and distant calls", () => {
  const data = compactFeed(
    current("arrivals", snapshot, 1000),
    "digest",
    new Map([["s", 0]]),
  );
  assert.deepEqual(data, {
    now: 1000,
    timestamp: 1000,
    version: "digest",
    updates: [["one", "20261218", [0, 2, 1040, 1000]]],
    notices: [notice],
  });
  assert.doesNotMatch(JSON.stringify(data), /private|secret/);
  assert.deepEqual(
    compactFeed(
      current("arrivals", snapshot, 1041),
      "digest",
      new Map([["s", 0]]),
    ).updates,
    [["one", "20261218", [0, 2, 6401, 1000]]],
  );
});
