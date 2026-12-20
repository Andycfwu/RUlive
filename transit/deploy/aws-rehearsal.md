# Private Ohio deployment

The synthetic demo uses one Ubuntu 24.04 Lightsail instance in us-east-2. Check the current deployment before creating anything. The five services share one host. Only SSH is permitted from the operator's current public IPv4 address. Keep both web and diagnostics ports closed to the internet.

## Reconnect from the original Mac

From transit, run the following commands with Node 24. The helper opens a background SSH tunnel and checks the synthetic feed. Open http://127.0.0.1:4189 on this Mac. Expect DEMO and simulated stops. The URL is local to the operator's computer.

```sh
node scripts/ohio-tunnel.mjs open
node scripts/ohio-tunnel.mjs status
node scripts/check-stack.mjs
node scripts/check-demo-mobile.mjs
```

Use `node scripts/ohio-tunnel.mjs close` to disconnect. Closing the tunnel leaves the instance running. Billing continues until deletion. The helper uses the ignored .preview/ohio directory containing config, private key, pinned known_hosts and a control socket. Protect this directory during cleanup. Never commit or upload it. If the operator network changes, update the Lightsail SSH rule to the new single IPv4 /32 through an authorized operator. If the instance address changes, check its identity and the pinned key before updating the local config. Never disable host key checks.

## Before a new launch

1. Secure the project owner sign-in with MFA. Use a separate, least-privileged operator identity for routine work. The transit application itself needs no AWS credentials or permissions.
2. Check the actual credit balance, plan, expiration, service eligibility and any other usage in Billing. The [AWS Free Tier FAQ](https://aws.amazon.com/free/free-tier-faqs/) advertises $100 for eligible new accounts. Do not count promotional credits until the console confirms them. Stop if the service requires an unexpected paid upgrade.
3. Check existing budgets first. Maintain a monthly cost budget tracking gross spend excluding credits. Suggested alerts are $5, $15 and $20 plus a forecast warning. Verify the email destination. [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) can lag. Set a separate teardown reminder before creating anything.
4. Price one Linux Lightsail bundle in us-east-2. The [published pricing](https://aws.amazon.com/lightsail/pricing/) lists $12/month for 2 GB RAM, 2 vCPUs, 60 GB disk and 3 TB transfer on the public IPv4 plan. Verify the current Region, hourly cost, included traffic, taxes and [credit coverage](https://aws.amazon.com/free/compute/lightsail/) first. Target one brief supervised session. Do not assume the entire $100 is available, leave it running between tests, or provision a second machine, database, NAT gateway, domain, snapshots or load balancer for this test.

## Prepare locally

In transit, verify the intended commit and run `node scripts/package-demo.mjs`. It reads HEAD, omitting uncommitted changes. Review the archive with `tar tzf`. Transfer just the printed tar.gz and matching .sha256 over SSH to a new private directory. Verify the host key independently. Keep the locally printed digest to compare at the destination. Never upload the full worktree, a live image, certificates, .gtfs, .env or AWS credentials.

## During an approved session only

Use a recent patched Linux host with current Docker Engine and Compose including BuildKit. Permit inbound SSH only from the operator's current address. Check [both Lightsail firewalls](https://docs.aws.amazon.com/lightsail/latest/userguide/understanding-firewall-and-port-mappings-in-amazon-lightsail.html) and remove other inbound rules. Leave web, Redis and diagnostics ports closed. The app listens through a private SSH tunnel. No public domain or TLS termination is part of this session.

Run from the new directory containing just the verified release and checksum. Compare the checksum with the trusted local value before extraction.

```sh
sha256sum -c rulive-demo-*.tar.gz.sha256
tar xzf rulive-demo-*.tar.gz
cd transit
docker compose config --quiet
docker compose up --build -d --wait --wait-timeout 90
docker compose ps
docker compose exec -T api node scripts/monitor.mjs
```

Require five healthy services, one loopback mapping on 4189, two fresh feeds, synthetic versions and no monitor problems. If any check fails, inspect `docker compose logs --tail 50` and stop the test. Do not enable live collection as a workaround.

On the operator laptop with port 4189 free, substitute the verified SSH destination and keep this session open.

```sh
ssh -o ExitOnForwardFailure=yes -N -L 127.0.0.1:4189:127.0.0.1:4189 USER@HOST
```

In another terminal, from the matching local transit checkout on Node 24, run `node scripts/check-stack.mjs`. Open http://127.0.0.1:4189. Expect DEMO and Test stop names. Tap LX, expand the board, switch appearance and reload. Confirm that the stream reconnects after reopening the tunnel. Record commit, architecture, duration, memory, any errors and eventual billing. Keep stress drivers local unless a separate cloud load test has been approved. This tunnel checks the laptop path only.

## Rollback and teardown

For a failed release use `docker compose down` from its transit directory before starting the previously verified bundle in a separate directory. Never run two collectors. Redis is ephemeral and service state repopulates automatically.

When the owner approves decommissioning, run `docker compose down`, verify `docker compose ps -a` is empty, close the SSH tunnel, then follow [AWS deletion instructions](https://docs.aws.amazon.com/lightsail/latest/userguide/delete-an-amazon-lightsail-instance.html) for the disposable instance. Check for attached resources and audit Billing again after it updates. Stopping containers or powering off the instance alone is insufficient.

## Later public pilot

Resolve Rutgers and TripShot permissions for ongoing access and display, map tile usage, rate limits and attribution. Review data handling, location privacy, accessible error messages, TLS, NAT-aware limits, externally delivered alerts and rollback ownership. Recheck live ETA accuracy, stale behavior and actual iPhone Safari location access on cellular and campus Wi-Fi. Before advertising capacity, run a distributed test through the intended TLS and proxy path, using synthetic feeds and a separate budget.

## 3D.5C verification · December 20, 2026

The first Ohio deployment used the 48-file synthetic release from 6dbaf896e8e7 on the $12/month Linux bundle. The build ran on the target with 2 GiB of swap. SHA-256 matched before extraction. All five health probes and the readiness monitor passed. The monitor saw 30 simulated vehicles and 1,500 prediction records. Only the operator's SSH rule was present, and both ends of the 4189 tunnel listened on loopback.

Chromium and WebKit mobile simulations showed the route controls after 380 ms and 418 ms respectively in one run over SSH. These numbers exclude full map readiness. Both verified LX, the arrival board, DEMO labeling, dark mode and the SSE response. The stack check passed before and after closing and reopening the tunnel. No cloud load test or live provider access was part of this release.

## 3D.5D · bounded synthetic capacity check

Use an approved test window on the private synthetic deployment. Close other rider tabs. Run from the Mac's transit directory on Node 24. Verify the current host, pinned key, release directory, service health and zero existing viewers before repeating. The driver exits if a competing stream exists at the backend preflight. Do not run during live service.

```sh
node scripts/ohio-tunnel.mjs open
node --input-type=module - --tunnel 3 < scripts/bench-stack.mjs
ssh -F .preview/ohio/config rulive-ohio \
  'cd demo-6dbaf89/transit && sudo docker compose exec -T worker node --input-type=module - --stages 21' \
  < scripts/bench-stack.mjs
```

The first test exercises the actual laptop → SSH → Nginx → Next.js → SSE path. It holds 16 streams and checks for a 429 response on the next request. The second runs a temporary Node process in the worker container and checks the edge again, then connects to Next.js on the private host. It opens ten connections per 100 ms across 27 test stops. Each stage requires a valid snapshot, 30 GPS records per update and reconstructed stop boards. All streams must drain before the next stage. The driver checks for a 503 response on the 1,001st backend stream. It does not change either configured limit.

While the 1,000-stream stage is holding, run `node scripts/check-demo-mobile.mjs --at-capacity` from a second terminal on the Mac. Once all streams drain, run `node scripts/check-stack.mjs` and `node scripts/check-demo-mobile.mjs` normally. The browser checks require the local Playwright browsers.

Snapshot latency runs from each connection attempt to its first complete snapshot. Backend update latency runs from the API's Redis read timestamp to the generator parsing the event on the same clock. The tunnel test omits update latency because the clocks can differ. Host CPU and available RAM are sampled roughly once per second, including the generator. The driver aborts below 256 MiB available memory. Gates require snapshot p95 below 2 seconds, maximum below 2.5 seconds, and on-host update p95 below 1 second. These checks cannot establish public internet capacity, battery use or performance under real provider traffic.

### Ohio results · December 20, 2026

Release 6dbaf896e8e7, one 2 GB Lightsail host, synthetic data. The SSH path delivered 16 snapshots and 96 updates, with 208 ms snapshot p95. Nginx rejected stream 17 from that same address with HTTP 429. Separate on-host Next.js measurements follow. The first four stages lasted about 45 seconds each. The last lasted 314.4 seconds including a 10.0 second ramp.

| Concurrent streams | Snapshots p95 | Updates p95 | GPS + ETA events | Errors | Minimum available RAM |
|---:|---:|---:|---:|---:|---:|
| 100 | 37 ms | 41 ms | 600 | 0 | 1,014 MiB |
| 250 | 43 ms | 119 ms | 1,500 | 0 | 992 MiB |
| 500 | 46 ms | 171 ms | 3,000 | 0 | 916 MiB |
| 750 | 39 ms | 445 ms | 4,500 | 0 | 840 MiB |
| 1,000 | 42 ms | 302 ms | 42,000 | 0 | 767 MiB |

Every stage drained. At 1,000 simultaneous streams all riders received 21 GPS and 21 board updates each. The configured API limit returned HTTP 503 on stream 1,001. Chromium and WebKit mobile checks through the tunnel still showed simulated LX arrivals via polling. The five containers used about 485 MiB in one sample with the driver included. Peak one-second host CPU was 89%. Lightsail reported a five-minute average CPU utilization of 7.75% and an average BurstCapacityPercentage of 0.13% in the 16:45 UTC bucket. Recheck longer workloads before relying on sustained burst capacity.

This establishes the configured backend ceiling under the tested fixture. The driver shares host resources with the application, excludes external network delay and does not draw maps. The short stages cover only three feed cycles, so p95 can vary between stages. For a public pilot, first address shared-IP limits and test the real proxy and TLS path from external clients, including concurrent fallback traffic.

After the test all five services were healthy with zero remaining viewers. The stack smoke check passed, and both mobile browser simulations received HTTP 200 on the SSE route again.
