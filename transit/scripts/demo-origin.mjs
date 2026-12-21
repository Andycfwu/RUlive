// Only the local tunnel or the HTTPS name assigned to this demo by Tailscale.
// No arbitrary targets, credentials, alternate ports or path prefixes.
export function demoOrigin(host = process.env.RULIVE_DEMO_HOST) {
  if (host === undefined) return "http://127.0.0.1:4189";
  if (
    !/^bus-demo(?:-[0-9]+)?\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.ts\.net$/.test(
      host,
    )
  )
    throw Error(
      "Expected the bus-demo Tailscale DNS name without scheme or path",
    );
  return "https://" + host;
}
