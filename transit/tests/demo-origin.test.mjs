import assert from "node:assert/strict";
import test from "node:test";
import { demoOrigin } from "../scripts/demo-origin.mjs";

test("demo checks use the local tunnel or a private HTTPS hostname", () => {
  if (process.env.RULIVE_DEMO_HOST === undefined)
    assert.equal(demoOrigin(), "http://127.0.0.1:4189");
  for (const host of [
    "bus-demo.tailabcd.ts.net",
    "bus-demo-1.example-sky.ts.net",
  ])
    assert.equal(demoOrigin(host), "https://" + host);
  for (const host of [
    "",
    "example.org",
    "bus-demo.example.ts.net:443",
    "bus-demo.example.ts.net/path",
    "user@bus-demo.example.ts.net",
    "https://bus-demo.example.ts.net",
    "bus-demo.example.ts.net.example.org",
  ])
    assert.throws(() => demoOrigin(host));
});
