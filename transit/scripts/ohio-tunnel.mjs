// Operator laptop only. The SSH config, key and pinned host key stay outside Git.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const cwd = fileURLToPath(new URL("../", import.meta.url));
const action = process.argv[2];
const host = "rulive-ohio";
const base = ["-F", ".preview/ohio/config", "-S", ".preview/ohio/tunnel.sock"];
function ssh(options, quiet = false) {
  const child = spawnSync("ssh", [...base, ...options, host], {
    cwd,
    stdio: quiet ? "ignore" : "inherit",
  });
  if (child.error) throw child.error;
  return child.status ?? 1;
}
if (action === "open") {
  if (ssh(["-O", "check"], true) !== 0) {
    const status = ssh([
      "-M",
      "-fNT",
      "-o",
      "ExitOnForwardFailure=yes",
      "-L",
      "127.0.0.1:4189:127.0.0.1:4189",
    ]);
    if (status) process.exit(status);
  }
  const response = await fetch("http://127.0.0.1:4189/api/vehicles", {
    signal: AbortSignal.timeout(8000),
    redirect: "error",
  });
  if (!response.ok || (await response.json()).version !== "synthetic")
    throw Error("Tunnel open, but the synthetic service is not ready");
  console.log("Private demo on this computer at http://127.0.0.1:4189");
} else if (action === "close" || action === "status") {
  process.exitCode = ssh(["-O", action === "close" ? "exit" : "check"]);
} else {
  console.error("Usage: node scripts/ohio-tunnel.mjs open|status|close");
  process.exitCode = 2;
}
