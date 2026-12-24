# Private TripShot cutover

The owner opted into a private live test on December 20, 2026 (New Jersey time) while the Rutgers DOTS request remains pending. The case receipt does not grant permission. The test carries an unresolved terms-of-use risk. No public rollout is authorized.

- [Rutgers Transportation](https://ipo.rutgers.edu/transportation/new-transit-tracking-tripshot) identifies the official rider service. The [TripShot terms](https://tripshot.com/terms-of-service) limit personal use and restrict copying and automated access in sections 4.1, 4.2 and 8.4. Whether separate feed terms authorize this integration remains unresolved.
- The [Transitland catalog](https://github.com/transitland/transitland-atlas/blob/main/feeds/tripshot.com.dmfr.json) lists the Rutgers static and real-time endpoints without a Rutgers-specific license. The previously downloaded archive has no license file. Public reachability alone does not establish permission.

## Scope requested

One noncommercial private server for the owner's devices. Store the schedule and route geometry from the Rutgers TripShot GTFS ZIP. Poll vehiclePosition and tripUpdate every 15 seconds each, cache current results for up to 90 seconds and show normalized positions and arrivals privately. No public service, alerts ingestion, historical storage or redistribution API.

## Verify and stop the private test

The fleet registry introduced in 3D.7B.2 retains identity pairs beyond the short live cache. This extends beyond the original request above. Review that retention separately before deploying. The worker stores its SQLite database in the private Compose fleet volume. A normal shutdown preserves that volume. If removal is required, stop the stack and remove only the identified fleet volume after verifying its Compose project.

The Ohio host runs one worker. The web app reads shared data only. The live image uses the [reviewed schedule build](../README.md#optional-approved-schedule-build). The [Ohio watchdog](operations.md) handles boot and recovery independently of Docker restart policies. Keep the operator opt-in out of Git.

With the private tunnel open, run `node scripts/check-live.mjs <schedule-sha256> [stop-id]` from transit. The default stop is Livingston Plaza (10071). The check reads the deployed app, verifies both polling responses against the schedule, then waits for updated GPS and stop predictions over SSE. Empty lists are valid when the feeds advance. A timeout warrants checking the monitor and source timestamps. This check cannot establish prediction accuracy.

From the live release's transit directory on the host, use the existing digest and retrieval date in release.env.

```sh
sudo docker compose --env-file release.env -f compose.yaml -f compose.live.yaml exec -T api node scripts/monitor.mjs
```

Stop collection if access is denied, the provider objects or the deployed scope exceeds confirmed terms. Disable the watchdog first. To take down the live stack and clear its in-memory cache, run the following from the same directory.

```sh
sudo systemctl disable --now rulive-watch
sudo docker compose --env-file release.env -f compose.yaml -f compose.live.yaml down
```

For rollback, switch to the previous synthetic release's transit directory and run `sudo docker compose up --no-build -d --wait`. Verify the DEMO badge and run `node scripts/check-stack.mjs` through the tunnel. Never mix live and synthetic feeds or run a second collector.

Review any provider response against schedule storage, refresh, polling limits, attribution, caching and private display. Keep correspondence outside Git. Public distribution requires a separate review.
