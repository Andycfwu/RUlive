// Verify the actual preview with just the public certificate sent to the iPhone.
import assert from "node:assert/strict";
import { X509Certificate } from "node:crypto";
import { readFileSync, statSync } from "node:fs";
import { get } from "node:https";
import { execFileSync } from "node:child_process";

const ip =
  process.env.LAN_IP ||
  execFileSync("ipconfig", ["getifaddr", "en0"], { encoding: "utf8" }).trim();
const host =
  execFileSync("scutil", ["--get", "LocalHostName"], {
    encoding: "utf8",
  }).trim() + ".local";
const root = new X509Certificate(
  readFileSync(".tls/preview/RuLive-iPhone.cer"),
);
assert(root.ca);
assert.equal(statSync(".tls/preview/server.key").mode & 0o077, 0);
function request(name, path, expected = 200, headers = {}) {
  return new Promise((resolve, reject) => {
    const req = get(
      {
        hostname: ip,
        port: 4443,
        servername: name === ip ? "" : name,
        headers: { Host: name + ":4443", ...headers },
        path,
        ca: root.toString(),
        rejectUnauthorized: true,
        agent: false,
        timeout: 12000,
      },
      (res) => {
        try {
          assert(res.socket.authorized);
          assert.equal(res.statusCode, expected, path);
          if (expected === 200)
            assert.equal(
              res.headers["permissions-policy"],
              "geolocation=(self), camera=(), microphone=()",
            );
          const leaf = new X509Certificate(res.socket.getPeerCertificate().raw);
          assert(leaf.checkHost(host));
          if (name === ip) assert(leaf.checkIP(ip));
          resolve(leaf);
        } catch (e) {
          reject(e);
        } finally {
          res.resume();
        }
      },
    );
    req.on("timeout", () => req.destroy(Error("Preview timed out")));
    req.on("error", reject);
  });
}
const leaf = await request(host, "/");
if (leaf.checkIP(ip)) await request(ip, "/");
await request(host, "/", 403, { Host: "invalid.example" });
for (const path of ["/.tls/preview/server.key", "/.gtfs/source.zip", "/.env"])
  await request(host, path, 404);
console.log(
  "Verified preview TLS, host policy, geolocation and private file isolation.",
);
