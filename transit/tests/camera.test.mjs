import assert from "node:assert/strict";
import test from "node:test";
import {
  easeHeading,
  turnDelta,
  viewingAngle,
  viewingZoom,
} from "../app/camera.ts";

test("follow camera takes the short way across north and the meridian", () => {
  assert.equal(turnDelta(179, -179), 2);
  assert.equal(turnDelta(-179, 179), -2);
  assert.equal(turnDelta(358, 4), 6);
  assert.equal(turnDelta(4, 358), -6);
  assert.equal(viewingAngle(Math.PI / 2), 32);
  assert.equal(easeHeading(22, 95, 0), 22);
  assert.ok(easeHeading(0, 120, 12000) < 4);
  assert.ok(easeHeading(179, -179, 16) > 179);
});

test("camera settles without overshooting at 30, 60 and 120 Hz", () => {
  const angles = [];
  for (const fps of [30, 60, 120]) {
    let angle = 20;
    for (let i = 0; i < fps * 4; i++) {
      const next = easeHeading(angle, 112, 1000 / fps);
      assert.ok(next >= angle && next <= 112);
      if (i === fps - 1) angles.push(next);
      angle = next;
    }
    assert.ok(Math.abs(angle - 112) < 0.001);
  }
  assert.ok(Math.max(...angles) - Math.min(...angles) < 0.5);
});

test("camera fits the shorter dimension on mobile without excessive zoom", () => {
  assert.equal(viewingZoom(390, 844), 19.65);
  assert.equal(viewingZoom(390, 844), viewingZoom(844, 390));
  assert.ok(viewingZoom(320, 568) < viewingZoom(390, 844));
  assert.equal(viewingZoom(1200, 910), 20);
  assert.equal(viewingZoom(390, 844, true), 18.72);
  assert.ok(viewingZoom(320, 568, true) >= 18);
  assert.equal(viewingZoom(844, 390, true), viewingZoom(390, 844, true));
  assert.ok(viewingZoom(1200, 910, true) < viewingZoom(1200, 910));
});
