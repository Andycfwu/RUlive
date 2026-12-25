import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { fleetAppearance } from "../app/fleet.ts";
import { identityGuard } from "../ingestion/identities.ts";

const vehicle = (label, id = "test-tracker", route = "LX") => ({
  id,
  label,
  route,
  time: 1000,
  point: [-74.43899, 40.52476],
  pattern: 0,
});
function lookup(label) {
  const v = vehicle(label);
  return fleetAppearance([v]).get(v.id);
}
const hash = (id) => createHash("sha256").update(id).digest("hex");
const reference = "4058:" + hash("test-tracker");

test("the two roster ranges of XD40s only get the three documented paint exceptions", () => {
  for (const start of [2305, 2501]) {
    for (let i = start; i <= (start === 2305 ? 2312 : 2510); i++) {
      assert.equal(
        lookup(String(i)).variant,
        { 2309: "xd40-stripes", 2501: "xd40-silver", 2503: "xd40-panel" }[i] ||
          "xd40",
      );
    }
  }
});
test("candidate catalog covers the 79 common numbers and preserves the exact electric label", () => {
  const labels = [];
  for (let n = 2000; n <= 12510; n++) {
    if (lookup(String(n)).variant !== "generic") labels.push(n);
  }
  assert.equal(labels.length, 79);
  for (let n = 4054; n <= 4058; n++)
    for (const suffix of ["", "E"]) {
      const number = n + suffix;
      assert.deepEqual(lookup(number), {
        variant: "electric",
        number,
        evidence: "roster",
      });
    }
  for (const [number, variant] of Object.entries({
    2685: "axess-23",
    2699: "axess-23",
    2741: "axess",
    2765: "axess",
    2951: "shuttle",
    2952: "shuttle-blue",
    2957: "shuttle",
    12491: "diesel",
    12500: "diesel",
  }))
    assert.equal(lookup(number).variant, variant);
});
test("no paint or arbitrary suffix conversion for unidentified or disputed vehicles", () => {
  for (const label of [
    "2313",
    "2322",
    "2953",
    "4053",
    "4059E",
    "4058e",
    " 4058",
    "4058 ",
    "04058",
    "4058.0",
    "2742E",
    "4058EE",
    "Bus 2501",
    null,
    "",
  ]) {
    assert.deepEqual(lookup(label), {
      variant: "generic",
      number: "",
      evidence: "unidentified",
    });
  }
  assert.equal(
    fleetAppearance([vehicle("4058", "")]).get("").variant,
    "generic",
  );
});
test("exact private pair survives a route change, while a reassigned tracker or number loses its paint", () => {
  const guard = identityGuard(reference);
  for (const bus of [
    vehicle("4058"),
    vehicle("4058", undefined, "All Campus"),
    vehicle("4058E"),
    vehicle("4057"),
    vehicle("4058", "another"),
    vehicle("2501", "other"),
  ]) {
    const before = structuredClone(bus);
    const { buses } = guard({ timestamp: 1000, buses: [bus] });
    const { identity, ...unchanged } = buses[0];
    assert.deepEqual(unchanged, before);
    const choice = fleetAppearance(buses).get(bus.id);
    if (bus.id === "other") assert.equal(choice.evidence, "roster");
    else if (bus.id === "test-tracker" && bus.label === "4058")
      assert.equal(choice.evidence, "paired");
    else
      assert.deepEqual(choice, {
        variant: "generic",
        number: "",
        evidence: "conflict",
      });
  }
  assert.equal(
    guard({ buses: [{ ...vehicle("4058"), identity: "conflict" }] }).buses[0]
      .identity,
    "conflict",
  );
});
test("malformed or non-unique reviewed references are rejected without logging private values", () => {
  assert.doesNotThrow(() => identityGuard());
  for (const bad of [
    "bogus",
    reference + ",4057:" + hash("test-tracker"),
    reference + ",4058:" + hash("new"),
  ])
    assert.throws(() => identityGuard(bad), {
      message: "Invalid or conflicting fleet references",
    });
});
test("simultaneous duplicate numbers, ETA disagreements and renumbering during selection suppress the model number", () => {
  const v = vehicle("4058"),
    another = vehicle("4058", "other", "B");
  assert.equal(fleetAppearance([v, another]).get("other").variant, "generic");
  assert.equal(fleetAppearance([v, another]).get(v.id).evidence, "conflict");
  assert.equal(
    fleetAppearance([v], [vehicle("4057")]).get(v.id).variant,
    "generic",
  );
  assert.equal(fleetAppearance([v], [another]).get(v.id).evidence, "conflict");
  assert.equal(
    fleetAppearance([v], [], vehicle("4057")).get(v.id).evidence,
    "conflict",
  );
  assert.equal(
    fleetAppearance([v], [v, v, vehicle(null)]).get(v.id).variant,
    "electric",
  );
});
