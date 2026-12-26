# RuLive Transit · TripShot vehicle positions and arrivals

Run from the bus worktree's transit folder with Node 24 and npm. Use `npm ci` for a fresh checkout. Import the local schedule before first use, then run `npm run dev -- --hostname 127.0.0.1` to preview at http://127.0.0.1:4188. For phone testing, use the private HTTPS preview below. Restart local servers after rebuilding. The old static export cannot supply live positions.

## Try it

Choose Livingston Plaza, tap LX to reveal the next available TripShot ETA, swipe up from the handle or tap the time, then open an arrival. Tap a map marker for a tracked bus and its report time. Try More for routes outside your campus. Use the campus selector or search for a stop. Pin stop persists on this browser. On the expanded board select BL while pinned at Plaza to test a route that skips the stop. The location button toggles optional browser geolocation on localhost or HTTPS. Choosing a stop or campus manually stops tracking. System, Light and Dark are under the appearance button.

## Automatic location

On localhost or trusted HTTPS, the app requests browser location on open unless a saved pin or the location arrow preference disables startup. Routes remain available during the permission request. The arrow toggles automatic location and remembers the preference. Manual campus or stop selection pauses tracking for this session. A pin prevents automatic changes. A hidden tab releases its watch. Coordinates stay in memory and are discarded when tracking stops.

The transit area follows the nearest TripShot stop and its campus tag. This approximates campus membership, especially near the Cook and Douglass boundary. Fixes over 150 metres in reported uncertainty or beyond 1 km from all stops leave the current selection unchanged. A 12–45 metre margin dampens jumps between nearby stops. The closest scheduled stop on the campus sets the first route shortcuts. Selecting a route restricts boarding suggestions to stops it serves. Search sorts by straight-line proximity. Swipe up to see up to three nearby alternatives within 1 km. Distances do not measure walking paths or establish boarding side.

## Private iPhone preview

Use a trusted Wi-Fi network where devices can reach each other. The preview has no sign-in and is reachable by other devices on that network. It binds the Mac’s private IPv4 address on port 4443. It does not open a public tunnel or modify the Mac’s trust settings.

1. With Node 24, OpenSSL 3 on PATH and the schedule imported, run `npm run build` then `npm run preview:https` from transit. Set LAN_IP if Wi-Fi uses a different interface from en0. Keep the Mac awake. Run `npm run check:https` in a second terminal to validate TLS with the public certificate, host checks, geolocation policy and file isolation.
2. Use Finder to AirDrop only `.tls/preview/RuLive-iPhone.cer` to your own iPhone. Compare the name and SHA-256 fingerprint with the terminal. Never transfer server.key. The one-use signing key is generated in memory and discarded. The server key stays on this Mac under the ignored .tls directory.
3. Follow [Apple’s profile installation steps](https://support.apple.com/en-us/102400) and [certificate trust instructions](https://support.apple.com/en-us/102390) for this specific local root. Root trust applies across the device. Remove the profile after testing under Settings → General → VPN & Device Management.
4. Open the printed HTTPS URL in Safari. Allow location. Test near a campus bus stop. The HTTP LAN preview only supports manual selection. If the network blocks peer traffic, use another trusted network. Never bypass a certificate warning.
5. Stop with Control-C. The server certificate lasts 29 days. If your IP changes, restart and use the printed .local URL where supported. For expiry or a hostname change, stop the server, remove the old phone profile, move `.tls/preview` to a private backup outside the repository, and restart to issue a fresh pair. Verify and install the new certificate. Never commit local certificates or keys.

## Data boundary

Use a local [Rutgers TripShot static GTFS archive](https://rutgers.tripshot.com/v1/gtfs.zip) saved at `.gtfs/source.zip` and run `npm run import:gtfs`. For an alternative location use `npm run import:gtfs -- /path/to/archive.zip`. This offline step validates the selected routes, stops, service dates and shapes before generating `app/gtfs.json`, `app/geometry.json` and the server-only `.gtfs/trips.json` index. Reimport once when upgrading from 3B. The archive and generated data stay out of Git. The importer checks every compressed path against the source coordinates. The map decodes each path only when needed. The file modification time is used as the snapshot date. The app embeds derived transit data, so keep it local pending review of reuse terms.

The December 18, 2026 Eastern snapshot covers 15 New Brunswick-area routes and 27 stops. The importer keeps scheduled variants and stop order, including repeated terminals. The map uses the most frequent pattern by trip count. A tracked bus detail shows its matched trip pattern. Campus groupings, colors and abbreviated titles are app metadata. The Eastern service calendar drives daily shortcuts, including overnight service. More includes off-day routes and shuttles. Shortcuts do not guarantee active buses. Review new route names, stop IDs and date-specific tests on refresh.

The server reads [TripShot GTFS-RT VehiclePositions](https://rutgers.tripshot.com/v1/gtfs/realtime/vehiclePosition) on demand. During fallback a visible page requests `/api/vehicles` about every 15 seconds. Each server process shares requests and backs off for 30 seconds on failure. Positions stay in memory. The app matches trip IDs to the imported network and tracks stable vehicle IDs. Unmatched trips, missing positions and reports 90 seconds old or older are excluded. Feed timestamps may differ from GPS acquisition times. Refresh the static archive and rebuild if the provider rotates trip IDs.

## Seasonal schedules and private fleet IDs (3D.7B)

The December 23 import adds Winter 1 and Winter 2 to the 15 base routes, with 27 stops. A reviewed archive can include numbered Winter, Spring, Summer or Fall loops with an optional “Break” in the short name. Trip IDs, stop patterns, service exceptions and paths come from that archive. No weekday or weekend trip is relabeled to fill a gap. Check the Eastern service-day list and seasonal routes from `npm run schedule:stage` before each schedule change. Refreshing the archive and rebuilding remain explicit operations.

The live ingestion worker reuses the decoded vehicle and trip-update feeds at their existing cadence. The worker records valid UUID and numeric label pairs across the Rutgers feed, including letter suffixes and trips outside the rider map. The New Brunswick map filters are independent. The synthetic worker and web fallback do not record identities. The private SQLite registry retains the first observation and latest GPS and ETA observation times per pair, in Unix seconds. It stores no paths, stop events, positions or rider information. An ETA observation alone does not establish a physical bus location. A matching number alone does not verify the bus model or paint.

Run `node ingestion/fleet.ts` in the worker environment to read the local registry without polling. Inspect rows with `needs_review=1` for reused labels or reassigned trackers. The default file is `.gtfs/fleet.sqlite`. The live Compose worker uses `TRANSIT_FLEET_DB` in a private persistent volume. Keep the file out of exports. The worker health field `fleet` reports registry availability independently of rider data health. A failed write retries on the next incoming feed. See [private cutover scope](deploy/tripshot-access.md) before enabling this release.

## 3D buses on all routes (3D.7H)

Tap a bus marker to follow it with a tilted map and a compact identity strip. Pinch to zoom, rotate with two fingers, or drag with two fingers to change pitch. Turning the view manually holds that angle. Tap the compass for north. Pan to explore, then tap Follow bus to resume. Tap or swipe up on the strip to see times and stops. Collapse the sheet to return to the bus. Exit restores the previous camera and route selection. An arrival in the list opens details first. A matching GPS fix adds View bus on map.

A matched scheduled path determines the heading and motion. The marker, camera and wheels share one animation clock. Reduced motion suppresses interpolation and automatic rotation. Missing GPS, missing shapes, off-route coordinates, and unavailable 3D graphics never generate replacement positions. A valid unmatched fix retains its ordinary marker. A missing fix removes it.

[Model sources and offline viewer](tools/axess/README.md) describe the five families and dated reference photos. The confirmed data is the reported label and tracker. Exterior matches are estimates. [Fleet selection](app/fleet.ts) uses a conservative catalog, separate number-specific finishes, the active GPS and ETA reports, and optional [reviewed pair checks](deploy/tripshot-access.md#reviewed-vehicle-identities). Duplicate numbers, changed identities and disputed labels receive a generic unnumbered model. The synthetic LX test is separate from the rider app and never starts a transit subscription.

Three.js loads on selection or a manual close zoom. Nearby models share the MapLibre WebGL context and geometry, with a 512-pixel paint atlas per visible number and route. The rider view limits overview models to 12 and leaves remaining pins selectable. Following a bus uses a single 1024-pixel atlas. Zoom below 16.5 restores pins. No additional TripShot requests or historical collection are needed.

For local performance checks, point `TEST_URL` at a loopback production build. Run `npm run bench:mobile` for cold opening and isolation, then `node scripts/bench-bus.mjs` for the moving view. Both use synthetic feed data and blank base tiles. The latter samples browser animation callbacks, recorded gaps, model readiness, WebGL output changes and a single shared canvas. It includes Chromium with a 4× CPU slowdown and a WebKit viewport. These timings do not measure a physical iPhone, GPU throughput, mobile data or sustained thermal behavior.

## Livingston buildings and terrain (3D.7J)

Tap any matched bus near Livingston Plaza, or zoom into Livingston by hand. The existing map loads the RuLive neighborhood from zoom 16.5. Following a bus in this area starts a little wider to include the street and facades. Pinch for a closer look. If the Business School or another building blocks the selected bus, a small area of that building fades. The normal overview, arrival board and location controls are unchanged. The independent `/lx-test` ride is always simulated.

### What the close view shows

The private catalog covers Livingston Apartments A, B and C, the Student Center, Dining Commons, Beck Hall, Tillett Hall, Carr Library, Lucy Stone Hall and Rutgers Business School, plus the pedestrian bridge. The compact exteriors keep the authored shapes and colors. The ground comes from the eleven verified RuLive walk meshes in viewer 17.5. It includes the street surfaces, markings, crossings, curbs, walks, plazas and planting, including the revised Student Center area. The release check compares every 14.5 landmark source hash with the matching 17.5 asset before combining them.

At zoom 17.35 the close view starts to blend in the terrain. The effect tapers near the edge of the Livingston pilot and the regular map takes over toward the Quads and elsewhere. Terrain changes the display only. It cannot determine accessibility or walking directions. TripShot, route matching, ETA calculations, the walking graph and the 15-second ingestion interval are unchanged.

- **Road contact.** Each vehicle samples both sides of its own front and rear axles on a 1 m pavement grid. Steep, inconsistent or missing samples fall back to level wheels on the center pavement, then to a 2 m ground sample where covered. Missing cells leave the original flat map active. All of these are model elevations. GPS coordinates remain unchanged.
- **Grounding and light.** Both building detail levels use the same registered elevation and retain their below-grade walls on terrain. A single shared shadow texture follows the surface, with a separate moving contact shadow for the selected bus. The lights are illustrative and do not track solar time.
- **Camera.** The bus and buildings share a local vertical origin. Its grade is smoothed over 150 ms with a 16 cm limit. Large camera jumps reset it. The existing follow, detach and recenter gestures and reduced motion preference still work.
- **Mobile limits.** Visible 112 m cells load first with a small margin for turning. Data Saver keeps only the compact neighborhood. Otherwise the limits are two concurrent ground requests and two building requests, up to ten ground cells and three detailed buildings. Compact devices keep at most six cells and a 512 px shadow texture. Slow frames reduce building detail. A phone in bus view caps the map raster at 2×, or 1.75× at 375 CSS pixels or narrower. Sustained slow rendering can lower that cap once to 1.5× until exit. HTML controls and the route overview keep their native resolution. All rendering shares the existing MapLibre canvas. Leaving the area aborts requests and disposes GPU resources.

### Staging and verification

Use Python 3.11 with NumPy 1.26.4, Shapely 2.2.0 and pyproj 3.7.2. From `transit` point `RULIVE_ROOT` at the read-only source checkout. The historical viewer releases must be present. Keep this preview private.

```sh
python -B tools/landmarks/stage.py "$RULIVE_ROOT"
python -B tools/landmarks/tiles.py "$RULIVE_ROOT"
python -B tools/landmarks/ground.py "$RULIVE_ROOT" --check-grid
node --experimental-strip-types scripts/check-landmarks.mjs
npm run check
npm test
npm run build
```

The import verifies the release receipts, manifests, EPSG 6526 grid, source meshes and local control points. It reprojects to Mercator offsets at the Livingston anchor, preserving heights relative to 35 m NAVD88. The ground audit checks the Plaza, Student Center, Quads coverage boundary and Business School underpass. On the reviewed LX pattern, 1,394 of 1,451 one-metre samples in the audit rectangle intersected road triangles. Of those, 1,393 also had a packed road sample. The 95th percentile absolute height difference from the source triangles was 4.5 mm. Shape coverage does not measure real-world GPS accuracy or replace a field survey.

The pack contains one compact neighborhood, ten detailed facades, one height index and 43 ground cells. Only the 55 content-addressed files are packaged. Keep the generated files and all receipts off GitHub. Every download is checked against its SHA-256 before decoding. Missing or mismatched files drop the affected detail and leave the route and controls available.

Run Playwright against the loopback production server with `TEST_URL` set. Stage the private catalog first to enable the asset tests. `BASEMAP=openfreemap node --experimental-strip-types scripts/bench-bus.mjs` follows simulated Plaza reports over real map tiles. It checks WebGL submissions for Apartment A and terrain, time until two-axle support, peak tile count and motion. The reported gzip total sums unique requested ground files. Animation callbacks are separate from GPU submissions and physical phone frame rates. For release steps see [private hosting and phone checks](deploy/iphone.md#private-livingston-buildings-and-terrain-3d7j).

## Marker motion

The first report places a marker immediately. Subsequent reports for the same vehicle and path animate along its TripShot shape. Catch-up lasts 500 ms plus 12 ms per metre of travel, capped at three seconds or the interval between fixes, whichever is shorter. Short hops finish sooner. The marker slows at the report. It waits there unless the following checks allow a brief estimate. The line overlay still shows the most frequent scheduled pattern, so a bus on a variant may leave that line. This bounds animation delay only. GPS acquisition, provider refresh and network latency still affect the age of the reported position. TripShot arrival times and raw reports remain independent of this visual estimate.

The client projects nearby reports onto the trip path, measures distance along the line, checks forward travel through turns and loop boundaries, and suppresses small position changes under four metres. Reports over 35 metres from the shape stay at their raw GPS coordinates. Long gaps over 35 seconds, changed paths and implausible jumps reset movement. These are local tuning choices. Reduced motion skips animation. A single frame loop runs while visible buses move.

### Conservative movement estimates

Only the map can move beyond a GPS fix. The feed, vehicle detail timestamp, Redis entries and arrival predictions keep the original data. The screen uses the feed clock plus monotonic elapsed time. No new network requests or timers for polling are needed.

- Require three consecutive reliable fixes on the same vehicle, route, pattern and path. Reports must be at most 10 seconds old when processed, 5–22 seconds apart, within 15 m of the path and free of competing matches more than 25 route metres apart.
- Use 75% of the lower of two observed forward speeds. Both must be 2.5–22 m/s and within a factor of two. Measure from confirmed offsets only. Repeated timestamps cannot extend the estimate.
- Follow the trip shape for at most 45 m or six seconds beyond catch-up. Stop advancing by report age 15 seconds. Cap the distance at the end of the shape and at the nearest pattern stop's straight-line distance minus 25 m. This can also suppress movement after leaving a stop. Skip estimates under four metres.
- The next GPS fix overrides the estimate. A bus that stops early can briefly appear ahead of its true location. Correct small overshoots along the path in half a second. If no update arrives, return to the matched fix at report age 25 seconds. The existing 90-second removal rule still applies. Reduced motion displays only confirmed positions.

## Feed status

LIVE indicates a fresh report for at least one displayed route. NO GPS means no fresh matched positions for those routes. OFF means positions are unavailable. Timings are app defaults, subject to provider review before public use. The separate `/api/arrivals` endpoint reads [TripShot TripUpdates](https://rutgers.tripshot.com/v1/gtfs/realtime/tripUpdate) with the same refresh and retry policy. Either feed can work independently.

The board uses absolute future arrival times for scheduled trips and stops matched to the static network. It omits expired, skipped, canceled, unmatched and delay-only events. Duplicate terminal events with the same route, stop, vehicle and timestamp collapse into one row. The UI counts down using server time, shows whole minutes rounded down and displays Due under one minute. An empty prediction list does not imply that a bus will never arrive. There is no simulated or timetable fallback. Use [Rutgers](https://ipo.rutgers.edu/transportation/buses/nb) for travel information.

MapLibre loads external styles and tiles from [OpenFreeMap](https://openfreemap.org/) using [OpenMapTiles](https://openmaptiles.org/). Basemap data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL. Map requests reveal the viewed area to the tile provider. The app does not transmit GPS coordinates to a transit service. The board remains usable without WebGL.

## Checks

Run `npm run check`, `npm test` and `npm run build`. With the preview running, use `npx playwright install chromium webkit` if needed and `npx playwright test`. Existing browser executables can be supplied via CHROME_PATH and WEBKIT_PATH. WebGL marker checks, swipe injection and simulated GPS tests target Chromium, with mobile flow and small-screen checks in both engines. Physical phone testing remains separate.

## Mobile benchmark

Build with `npm run build`, serve on loopback with `npm start -- --hostname 127.0.0.1`, then run `npm run bench:mobile` in another terminal. Set CHROME_PATH for an existing Playwright Chromium installation. TEST_URL can select a different local port. RUNS defaults to five cold browser contexts. Run without competing builds or tests.

The benchmark uses a 390 × 844 CSS pixel viewport, 2× pixel density, 4× CPU slowdown, 70 ms latency, 5 Mbps downstream and 2 Mbps upstream. It fixes the service date, supplies controlled bus and arrival responses, disables location and substitutes empty basemap tiles. It measures the app, including MapLibre initialization and route geometry, without load on TripShot or the tile provider.

- routesMs measures the first animation frame with the weekday LX shortcut. markersMs measures the first frame with a stop marker and all four test buses in the DOM. Neither measures complete basemap paint.
- isolateMs measures from the LX click event through the frame after the ETA and single bus appear. This is a scripted interaction, not field INP.
- lcpMs, cumulative layout shifts excluding recent input, and long-task time above 50 ms before the click are lab diagnostics. JS sizes are same-origin Next.js resource bodies. Heap is one Chromium JS heap sample after isolation, excluding GPU memory.

Baseline on 9a73b3a with Chromium 159.0.8154.6 across five runs yielded median route readiness of 742 ms, marker readiness of 1,593 ms, LX isolation of 45 ms and LCP of 1,360 ms. JavaScript was 544 KiB transferred and 2,374 KiB decoded. These measurements do not predict physical phone or provider latency.

### Milestone 3D.2 results

Five fresh contexts per build, same browser and conditions as above. Medians are rounded. The baseline is the checked 3B build, and the final pass includes marker reuse.

| Measurement | Baseline | Optimized |
| --- | ---: | ---: |
| First route controls | 742 ms | 608 ms |
| Map markers present | 1,593 ms | 1,498 ms |
| LX click to isolated state | 44.9 ms | 44.2 ms |
| Largest contentful paint | 1,360 ms | 1,240 ms |
| Layout shift score | 0 | 0 |
| Pre-click long-task blocking | 201 ms | 254 ms |
| JavaScript transferred | 544 KiB | 432 KiB |
| JavaScript decoded | 2,374 KiB | 1,605 KiB |
| Sampled JavaScript heap | 12.3 MiB | 10.3 MiB |

The importer verifies every path survives encoding exactly. All 38,773 points and 10,950 route/date comparisons for 2026–27 matched the original snapshot. Decoding paths on demand and sharing calendar windows reduced startup bytes. Reusing campus and shared stop markers preserves their DOM nodes when filtering. The observed LX timings are effectively unchanged. Long-task blocking increased with considerable variability (188–281 ms baseline, 220–518 ms optimized). Investigate that on real devices before making responsiveness claims. No field INP, battery or full map paint measurements were taken.

Use `IDLE=1 RUNS=3 npm run bench:mobile` for an additional six-second sample of Chromium ScriptDuration after LX isolation settles. Comparing the compressed build before and after switching to ETA boundary timers, median idle scripting fell from 11.2 ms to 0 ms reported during this quiet fixture. The vehicle and arrival polling intervals are unchanged. This check excludes feed refreshes and moving vehicles.

## Standalone ingestion (3D.4A and 3D.4B)

From this directory with Node 24, installed dependencies and the same local GTFS import as the web app, run `npm run ingest` for one live check. It prints JSON health and exits nonzero if either feed fails. No Next.js build, running website, renderer or database is required.

For a supervised local session run `npm run ingest -- --watch`. Inspect `curl -i http://127.0.0.1:4190/health` and stop with Ctrl+C. SIGINT and SIGTERM cancel pending downloads and timers. Each feed runs independently every 15 seconds with a 6.5 second request timeout and a 30, 60, then 120 second retry delay after consecutive provider failures. Health reads never poll TripShot. The loopback endpoint returns 200 when both feeds are healthy and 503 otherwise.

- `starting` means no completed attempt. `ok` includes valid snapshots with zero matching rows.
- `degraded` means the last attempt failed but a fresh prior snapshot remains. `unavailable` means there is no usable snapshot after startup. Counts exclude expired rows and passed arrivals. A null count means unavailable data.
- `timestamp` is the accepted feed header time and `lastSuccess` is local receipt time in Unix seconds. Neither establishes GPS acquisition time. Older snapshots cannot replace newer fresh ones.

The shared TypeScript contracts and TripShot adapters live in `core/`. Both consumers use the imported trip index and static network. Restart after importing a new schedule. The worker holds the latest snapshots in memory and exposes them internally via feed.read(). Only diagnostics are served over HTTP. It keeps no history.

The on-demand web readers can also request upstream data during a shared service outage. Keep watch mode local and temporary pending provider review. Do not deploy or schedule unattended collection as part of this setup.

## Shared live state with Redis (3D.4C)

Use a dedicated local Redis 7 instance. From this directory, run `npm run redis:local` with redis-server on PATH or under .preview/bin. This binds 127.0.0.1:6391 and disables snapshots and append-only persistence. Stop with Ctrl+C. No Redis server binary or credentials belong in Git.

In another terminal, run these commands after importing GTFS.

```sh
export TRANSIT_REDIS_URL=redis://127.0.0.1:6391
npm run ingest
npm run redis:inspect
```

The inspector is a separate consumer. It defaults to this loopback address and only reads Redis. It reports timestamps and fresh counts, returning a nonzero exit code on missing or unavailable feeds. For a supervised session run `npm run ingest -- --watch` with the same environment. Without TRANSIT_REDIS_URL the worker stays memory-only. No public endpoints or browser credentials are required.

Each accepted full snapshot goes into one hash per feed at `rulive:transit:v1:<GTFS sha256>:buses` or the corresponding `:arrivals` key. A Lua script accepts only newer provider timestamps, sets expiry at the report time plus 90 seconds and publishes the timestamp on the key's `:updated` channel. Notifications are hints. Read the latest snapshot on connection or reconnection. Read-time filtering still removes stale reports and expired predictions. The GTFS archive must match across processes.

The redis field in each health report describes the last write attempt (disabled, pending, published, already-current or unavailable). Configured write failures produce HTTP 503 or a nonzero one-shot exit. The worker continues local collection and retries writing the latest fresh snapshot after five seconds. This does not coordinate upstream polling across multiple workers. Run one collector. Web delivery uses shared state when available.

With the local instance running, `npm run test:redis` uses unique temporary keys and synthetic records. It checks independent clients, expiry, ordering, notifications and reconnection without querying TripShot.

## Real-time API and Server-Sent Events (3D.4D)

Start Redis as above. In a second terminal run `npm run api` from transit. It binds to 127.0.0.1:4191 and uses TRANSIT_REDIS_URL or the local Redis default. It never polls TripShot. In a third terminal run `TRANSIT_REDIS_URL=redis://127.0.0.1:6391 npm run ingest` to publish once. Append `-- --watch` for supervised live refreshes. Stop each process with Ctrl+C after testing.

- `curl -i http://127.0.0.1:4191/v1/snapshot` returns version (GTFS archive SHA-256), now (Unix seconds), buses and arrivals. Each feed is the existing web API payload or null if unavailable. Empty arrays represent valid feeds. One available feed is enough for HTTP 200. Both unavailable gives 503.
- `curl -N http://127.0.0.1:4191/v1/events` opens an SSE stream, including when waiting for data. Every connection starts with a named **snapshot** event containing the full state. **buses** and **arrivals** events each replace only that feed. JSON null clears the corresponding feed. EventSource retries after three seconds and receives a new snapshot without replay. Named heartbeat events arrive every 15 seconds.
- `curl -i http://127.0.0.1:4191/health` reports Redis reads, subscription readiness, both feed timestamps and connected clients. HTTP 200 requires both fresh feeds and a working Redis subscription.

Consumers should check the schedule version, age records using server time, clear GPS and predictions after 90 seconds from their report times, and drop passed arrivals locally. Whole-feed expiry sends null. Individual countdown changes do not generate network events.

One subscriber per API process serves all viewers. Timestamp notifications trigger Redis reads and a five-second reconciliation repairs missed notifications. A slow stream with over 1 MiB queued is disconnected on the next broadcast. No event history is kept. The service is loopback only. The web server forwards the stream to same-origin clients.

Run `npm run test:redis` against the local Redis instance to include HTTP, multi-client stream, expiry, resync and reconnect tests. They use isolated synthetic keys and ephemeral API ports.

## Web streaming and polling fallback (3D.4E)

The web app works on its own in polling mode. To test streaming, start the three local processes above from transit in separate terminals while the web preview is running.

1. `npm run redis:local`
2. `npm run api`
3. `TRANSIT_REDIS_URL=redis://127.0.0.1:6391 npm run ingest -- --watch`

Open the existing HTTP or HTTPS preview. A visible tab connects to its own origin at `/api/events`. Next forwards the stream from loopback port 4191. The initial snapshot covers both feeds. Subsequent events replace individual feeds. Hidden tabs close their connection and cancel polling. Returning to the tab requests a new snapshot.

A missing feed switches only that feed to polling. A failed stream, incompatible schedule, unsupported EventSource, 2.5 seconds without an initial snapshot or 35 seconds of silence triggers fallback. The browser retries streaming after 15 seconds when supported. Polls use `/api/vehicles` and `/api/arrivals` every 15 seconds with a 30-second error retry. The server prefers a matching fresh API snapshot, then uses the existing on-demand TripShot readers. A recovered stream cancels pending polls when its feed is at least as recent. Existing freshness and countdown rules still apply.

For a recovery check, inspect the browser network panel and stop the API. Confirm both polling requests appear, restart the API and verify the stream resumes without reloading. Stop all three local services after the supervised session. Mobile regression tests and benchmarks isolate their fixtures from live streams.

## Local monitoring and recovery (3D.4F)

Run `npm run monitor` from transit while the worker and API are running. It checks the full streaming setup once and exits nonzero if either process is unreachable, unready, using a different GTFS archive from the local import, or the worker is memory-only. This command does not start services or contact TripShot. A stopped backend can coexist with a functioning polling-only preview.

Both processes expose loopback-only diagnostics. Use port 4190 for the worker and 4191 for the API. The worker port works with curl and the monitor command. Browser Fetch may block that port.

| GET endpoint | Meaning |
| --- | --- |
| /live | HTTP 200 if the process can respond, including during a dependency outage |
| /health | HTTP 200 when ready or 503 with per-feed diagnostics. Worker times are Unix seconds. The API reports Redis and subscription status and viewer count. |
| /metrics | Prometheus text, available during outages. Metrics are process-local and reset on restart. |

For a spot check run `curl -sS http://127.0.0.1:4191/metrics`. Scrape both processes separately for time series. No external collector, dashboard, paging service or retention is configured.

- `transit_ready` and `transit_feed_available` distinguish service readiness from individual feed availability. A valid empty snapshot has zero rows. Unavailable feeds omit age and row samples.
- `transit_feed_age_seconds` measures provider header age. It cannot establish when a GPS unit sampled its position.
- `transit_operation_duration_seconds` is a histogram by service, operation, feed and outcome. Its count series includes failed attempts. Snapshot latency measures local response preparation, excluding network delivery.
- `transit_sse_clients` and `transit_sse_total` track viewers, connections, departures, slow-client drops and feed broadcasts. One broadcast can reach multiple viewers.
- `transit_recoveries_total` counts recoveries after an observed failure. Structured stderr entries include service, component, feed and observed outage duration on recovery. Repeated failures in the same state are suppressed. Logs and metric labels omit connection strings, bus records and rider information.

### Responding to failures

1. If a process is unreachable, check the local command and listening port. Start the missing service once. An upstream outage alone does not require restarting either process.
2. If TripShot fails, inspect the affected feed's error, failures and nextPollAt. Its collector backs off independently to at most 120 seconds. A valid response resets it to 15 seconds. The normal 90-second freshness limit still applies. The separate web fallback retains its existing retry policy.
3. If Redis fails, check the local Redis process and the worker's nextWriteRetryAt. While a snapshot is fresh, the worker retries publishing it at five-second intervals without extra provider calls or extending expiry. The API reconciles subscriptions and reads every five seconds. A bad snapshot clears only that feed. A newer valid publication restores it.
4. If schedule versions differ, use the same static import for both processes and rebuild the preview. Recheck `npm run monitor` and confirm both feeds have current timestamps.

## Synthetic rider load test (3D.4G)

Run from transit on an otherwise quiet Mac with Node 24, a local GTFS import, and redis-server on PATH or in .preview/bin. Build once with `npm run build`. Run `npm run bench:load` for 50, 150, 300 and 500 concurrent riders. Each stage uses three pairs of updates spaced three seconds apart. For a longer check at the normal feed cadence run:

```sh
RIDERS=500 ROUNDS=5 INTERVAL_MS=15000 npm run bench:load
```

- The driver starts dedicated loopback processes. Redis on 6397 uses a temporary password with persistence disabled. The API on 4196 uses a synthetic namespace. A separate production Next server on an ephemeral port serves only GET /api/events. The load generator cannot target a remote host. Leave TRANSIT_LOAD_TEST unset outside the child processes.
- The generator writes synthetic full feeds to Redis, bypassing ingestion and TripShot. Each simulated rider opens one HTTP/1.1 stream via the real web proxy. The test ramps in groups of ten with at least 50 ms between groups. It checks the API client count, snapshot and update timestamps, complete SSE frame boundaries, fixture markers, duplicates, errors and teardown. It excludes heartbeat frames from update counts.
- The report includes initial snapshot time per connection, Redis publication to complete SSE frame arrival, and sampled resident memory in MiB. Latencies include local driver overhead. Sampled memory during ramp and after delivery can miss short peaks. The client inspects stream frames, reconstructs each stop board and validates its records without rendering a map.
- A passing stage requires every connection, snapshot and expected feed event, zero client errors, zero API clients remaining within five seconds, initial snapshot p95 under 2 seconds and max under 2.5 seconds, and combined update p95 under 1 second. These are local test targets. The driver stops after a failed stage. A nonzero exit can also indicate an incomplete test, including host resource limits.
- RIDERS accepts up to 12 comma-separated stages of 1–750 clients. ROUNDS accepts 1–121 paired broadcasts. INTERVAL_MS accepts 2000–15000. The driver stops if a combined RSS sample exceeds 1600 MiB. Keep the normal Redis, API and worker out of this test. No kernel tuning is required.

### Previous whole-network baseline (3D.4G)

On the 8 GiB Apple silicon development Mac with Node 24.14.1, an accelerated run delivered the following results. Each stage broadcast three GPS and three arrival updates per rider. Every passing stage had zero errors and released all clients.

| Riders | Initial snapshot p95 | Update p95 | Delivered / expected |
| ---: | ---: | ---: | ---: |
| 50 | 25 ms | 40 ms | 300 / 300 |
| 150 | 17 ms | 110 ms | 900 / 900 |
| 300 | 19 ms | 184 ms | 1,800 / 1,800 |
| 500 | 17 ms | 302 ms | 3,000 / 3,000 |
| 750 | 15 ms | 788 ms | 4,500 / 4,500 |

An exploratory 1,000-rider stage hit macOS ENOBUFS when the driver attempted a loopback health connection. It did not produce a valid capacity measurement. The shipped test caps stages at 750 to avoid repeating that condition on this host. Production capacity requires separate load-generator hosts and representative network, TLS and deployment conditions.

Each update pair contained 30 synthetic buses and 1,500 predictions. The arrival feed alone was roughly 276 KB of JSON versus 4 KB for GPS. At 500 riders, full broadcast pairs every 15 seconds imply about 75 Mbit/s of uncompressed average outbound payload before initial connections, protocol overhead or burst headroom. This is a payload estimate. No external network capacity was measured.

A separate normal-cadence run held 500 simultaneous streams for 61.4 seconds after a 2.6-second ramp. All 500 snapshots and 5,000 feed events arrived. Snapshot p95 was 19 ms, GPS p95 was 29 ms and arrivals p95 was 303 ms. The slowest update took 327 ms. There were no observed client failures or remaining streams. Sampled peak RSS was 446 MiB for Next, 232 MiB for the API, 8 MiB for Redis and 331 MiB for the generator. Use 500 as a local regression target. This short run does not establish long-term stability, physical phone performance, reconnect storm capacity or the maximum number of production riders.

## Stop subscriptions (3D.4H)

The web client opens `/api/events?stop=10071` for Livingston Plaza or the corresponding ID for the selected stop. One connection supplies all vehicles so route isolation stays local. The initial snapshot includes only that stop's predictions. Later patch events carry a base timestamp and a new ordered board. Each entry is either a full new prediction or a tuple containing the prior row index, new arrival and new report time. Omitted rows disappear. An empty board is valid. Null clears availability. A missing base closes the stream and uses polling until a fresh snapshot. A stop change always opens a new stream. The browser sends X-Transit-Stop on fallback arrival reads. Internal API consumers without a stop keep the full protocol.

The load driver now spreads riders over 27 synthetic stops and reports mean uncompressed bytes per GPS and arrival update pair, excluding initial snapshots, heartbeat and HTTP overhead. Compare with the previous 280 KB baseline above. The fixture changes times every cycle and keeps trip identities stable. Turnover and reconnects cost more.

## Deployment boundaries and schedule staging (3D.4I)

Set TRANSIT_SHARED_ONLY=1 for deployed web processes. The packaged web service sets it by default. It never falls through to a provider request. Missing shared data returns 503. The standalone developer preview still supports on-demand polling. Deployed web requests for arrivals or SSE require one known stop. The internal API defaults to 1,000 simultaneous streams. Set TRANSIT_STREAM_LIMIT to a positive integer up to 10,000 for a measured environment, leaving capacity for recovery. The client spreads reconnects over a randomized interval and backs off on repeated failures.

Use `npm run schedule:stage` to validate the local .gtfs/source.zip or pass another local archive after `--`. The importer checks coverage and geometry in a temporary directory, then atomically replaces .gtfs/candidate.zip on success. Invalid inputs leave the active build and previous candidate alone. Compare the reported SHA-256 with the running services and review service changes before promotion. A new build must use one archive across web, worker and API. Never commit a downloaded ZIP or generated data.

After provider authorization, a scheduled job may run `TRANSIT_ALLOW_DOWNLOAD=yes npm run schedule:stage -- --download` to fetch and validate the fixed provider archive. No automatic download or publication is enabled by default. The online check limits input to 32 MiB. Real-time responses are limited to 8 MiB each. Run `npm audit` after dependency updates. The protobufjs-cli glob override addresses the transitive advisory while preserving its glob.sync interface.

## Private deployment rehearsal (3D.4J)

From this directory use a current Docker Engine and Compose v2 or later with BuildKit. Only local Docker was tested. No local npm install, map assets, AWS account, passwords or TripShot downloads are needed. Build on the target architecture. Always use a trusted local builder. Run the following from a clean checkout.

```sh
docker compose up --build -d --wait --wait-timeout 90
docker compose exec -T api node scripts/monitor.mjs
node scripts/check-stack.mjs
docker compose down
```

The last check requires Node 24 on the host. During the test open http://127.0.0.1:4189 on the host. Expect DEMO, test stops, simulated ETAs and invented route geometry. The browser still requests basemap tiles from OpenFreeMap. Only the synthetic schedule and fixture are used by the default stack. Never use the rehearsal for travel.

Nginx publishes one loopback port. Redis, the single worker, the API, and Next run as separate unprivileged processes sharing its network namespace. They bind internal services to loopback. The shared namespace is a single trust boundary and single-host failure domain. Redis is disposable. Recreate the whole project together after an edge change. The worker owns the sole diagnostics listener before starting its polling loops. Never scale it out without coordination. Container health probes test liveness. Run the monitor separately to verify feed freshness and Redis publication. Logs rotate locally. The edge disables SSE buffering, restricts public paths, and allows 16 concurrent streams per source address. Shared campus NAT needs a separate limit review before public testing.

### Optional approved schedule build

Keep both the archive and derived images private. Only after reviewing the candidate from schedule:stage, export GTFS_SHA256 with its exact digest and GTFS_RETRIEVED with the original UTC download timestamp. Run `node scripts/build-schedule.mjs`. This builds locally and never starts collection. A dedicated build context contains one archive. Docker can cache that input locally. The runtime image retains derived records and the trip lookup. It excludes the ZIP, certificates and local environment files.

For an authorized live test only, stop the rehearsal, then use the two Compose files together with `docker compose -f compose.yaml -f compose.live.yaml up --no-build -d --wait --wait-timeout 90` with the reviewed variables and TRANSIT_ALLOW_COLLECTION=yes. Without that explicit opt-in the worker exits before contacting TripShot. Check the monitor and version, then stop with the same files and `down`. The live override disables Docker worker restart. On Ohio, [the private watchdog](deploy/operations.md) handles recovery. Disable it before intentionally stopping services. Keep the previous approved image and digest for rollback. Collection permission, polling limits, public display and redistribution must be resolved separately. Do not upload a schedule image for a synthetic trial.

## Private release verification (3D.4K)

See the [AWS rehearsal checklist](deploy/aws-rehearsal.md) for the credit checks, transfer, private tunnel, rollback and teardown. Run `node scripts/package-demo.mjs` locally to produce a compressed source archive and SHA-256 file under .preview from committed transit inputs only. This does not start any services or transfer anything.

For local verification, start the default synthetic Compose project and close other clients. All tests below assume the project is otherwise idle. Use the existing Node 24 and Playwright install on the host with Chromium and WebKit available. Run the tests sequentially. CHROME_PATH and WEBKIT_PATH can override the browser launch paths.

- `node scripts/check-demo-mobile.mjs` checks the initial route list, LX isolation, ETA, board, dark mode, demo labeling and stream response at a 390 × 844 viewport. The timing measures route button visibility on this host, excluding full map readiness and physical phone networking.
- `node scripts/check-recovery.mjs` deliberately stops and starts the disposable local Redis, API and worker containers. It checks monitor transitions, browser polling, reconnection, expiry of both feeds, restoration of the selected ETA and release of clients. Allow several minutes. If interrupted, use `docker compose up -d --wait` and repeat the monitor check.
- `docker compose exec -T worker node --input-type=module - 1000 41 < scripts/bench-stack.mjs` runs the generator inside the test Linux namespace. The first argument selects 16, 100, 500, 750 or 1000 riders. The second sets one to 41 paired updates for the last wave. The driver verifies 16 edge connections and an HTTP 429 for the next from the same IP. Larger stages connect directly to Next inside the private network, ramping by 25 and then 50 every 100 ms with a full disconnect in between. The test checks the overflow 503 at 1000, each reconstructed board, GPS timestamps and stream cleanup. Use only on the local synthetic stack.
- During the steady 1000-client stage only, run `node scripts/check-demo-mobile.mjs --at-capacity` in another terminal to verify the polling path at saturation. WebKit may report a cancelled EventSource, so this check verifies the HTTP refusal separately and requires both successful fallback requests.

The local Linux stress driver shares CPU and memory with the worker. It excludes carrier latency and HTTPS. Connection timing is measured from each open to the first complete snapshot. Aggregate delivery and cleanup checks do not measure end-to-end data accuracy. Keep the macOS 750-client cap in bench:load. Do not raise deployment limits based on a local test alone.

### Local observations, December 20, 2026

The ARM64 Linux Compose test ran 1,000 streams for 614.9 seconds including a 2.05-second ramp. All 1,000 initial snapshots, 41,000 GPS events and 41,000 incremental boards arrived with zero observed errors. Initial snapshot p95 was 57 ms and the slowest was 116 ms. All streams closed. A separate earlier wave of 1,000 also passed. The backend refused the 1,001st stream. Nginx served 16 simultaneous streams from one source and rejected the 17th. These are configured limits. Capacity for campus networks, distributed riders and public traffic remains unmeasured.

Redis loss degraded readiness and recovered after restart. Stopping the API caused polling and an unavailable response. Chromium reconnected without refreshing the page. After stopping the worker, both feeds expired about 86 seconds later, within the 90-second freshness window measured from the last report. Restarting the worker restored the selected LX ETA. The mobile demo checks passed three times each with streaming and at capacity in Chromium and WebKit. One earlier WebKit page-load error did not recur. No physical device result is implied. The committed-input demo also passed the stack smoke test in a separate emulated Linux AMD64 project on a different loopback port.

The macOS 500-rider run at 15-second intervals logged all 121,000 updates with zero recorded errors over 30 minutes. Its final statistics step exceeded the call stack while spreading latency samples into Math.max. Treat that first report as incomplete. After replacing the spread with a reduction and covering 181,500 samples in a regression test, the 500-rider rerun at two-second intervals passed all gates. It held 241.3 seconds, delivered 121,000/121,000 updates and drained every client. Initial snapshot p95 was 16 ms, GPS p95 54 ms, ETA p95 65 ms, combined update p95 62 ms and maximum update latency 156 ms. Mean uncompressed update pair size was 5,728 bytes per rider, about 98% below the former 280 KB full-board fixture. Real traffic and trip turnover will change the savings.

## Offline pedestrian graph (3D.6B)

This research build covers Livingston, Busch, College Avenue, Douglass and Cook in one continuous WGS84 rectangle including downtown and intervening neighborhoods. The source is [Geofabrik New Jersey](https://download.geofabrik.de/north-america/us/new-jersey/), © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) under ODbL. Keep this database separate from Rutgers and TripShot data. Retain attribution and review ODbL obligations before publishing derived data. Neither the web app nor the transit services load this graph.

Run from transit with uv and curl. The Python 3.11 extractor pins pyosmium and checks the PBF SHA-256 before reading. Only the download and initial dependency setup need network access. For a future refresh, verify the new dated extract against the distributor checksum, update the URL and digest in extract.py and here, then repeat the audit. A retired archive URL requires the cached input or a deliberate refresh.

```sh
mkdir -p .preview/walk
d=.preview/walk
curl -fSL --retry 2 https://download.geofabrik.de/north-america/us/new-jersey/new-jersey-261220.osm.pbf -o "$d/nj.osm.pbf"
uv run --python 3.11 tools/walking/extract.py "$d/nj.osm.pbf" "$d/area.json"
uv run --python 3.11 python tools/walking/graph.py "$d/area.json" "$d/graph.json"
uv run --python 3.11 python -m unittest discover -s tools/walking
# Optional proximity screen using an existing local schedule
uv run --python 3.11 python tools/walking/audit.py "$d/graph.json" app/gtfs.json
```

The ignored area.json retains highway node references, including breaks outside the bounds. Graph schema 1 uses OSM IDs as keys. Nodes hold [longitude, latitude, tags], ways hold selected tags, and edges hold [from node, to node, way, metres, bidirectional]. Distances use a local equirectangular approximation. Each consecutive pair contributes once regardless of walking direction. Explicit reverse pedestrian one-ways swap the endpoints. Vehicle one-way rules do not impose pedestrian direction.

Only shared node IDs connect ways. The filter keeps mapped footways, pedestrian streets, steps, paths and outdoor corridors, plus selected shared roads with explicit pedestrian permission. It omits polygon interiors and perimeters tagged area=yes, uncertain barriers, conditional access, indoor paths and implicit roadside walking. It never inserts connections across gaps. Missing OSM tags, turn restrictions in relations, unmarked crossings, construction changes and entrances still need review. No boarding links, routing instructions or accessibility guarantees are provided.

### December 20, 2026 extract

The PBF timestamp is 21:21:20 UTC. The graph has 27,668 nodes, 6,466 ways, 29,357 segments and 503.103 km of summed segment length across the study rectangle, including non-university streets and trails. It contains 4,928 junctions with at least three neighbors, 2,770 crossing nodes and 86 stair ways. All retained segments in this snapshot are bidirectional. The largest of 325 weakly connected components has 20,165 nodes. Clipping, missing tags and conservative exclusions can split otherwise connected paths.

| Schedule campus | Stops | Within 25 m of any segment | Within 25 m of largest component |
| --- | ---: | ---: | ---: |
| Livingston | 4 | 4 | 4 |
| Busch | 9 | 9 | 8 |
| College Ave | 7 | 7 | 7 |
| Douglass | 4 | 3 | 3 |
| Cook | 2 | 2 | 0 |

Both local schedule snapshots (d14149f9 and 76803e0d) produced these counts. The screen excludes off-campus 33 Knightsbridge Road. It uses point-to-segment distance without inferring correct curb, crossing or pedestrian access. Component roots are the smallest node IDs for this build only.

Review Red Oak Lane first. Its closest retained segment is 59.5 m away in a two-node component. The road centerline runs near the stop but provides no verified walking connection. Rodkin is 2.0 m from a 56-node component. Lipman Hall and Biel Road are 7.0 and 5.6 m from the same 675-node component. Preserve those gaps until independently checked. Hill Center's directional stops also require separate boarding-side verification even though both pass the proximity screen.

## Boarding and approach review (3D.6C)

Re-run extract.py from 3D.6B once with the cached PBF to include standalone bus platforms and OSM bus route memberships. Then run from transit with a local schedule.

```sh
d=.preview/walk
uv run --python 3.11 tools/walking/extract.py "$d/nj.osm.pbf" "$d/area.json"
uv run --python 3.11 python tools/walking/boarding.py "$d" app/gtfs.json
uv run --python 3.11 python tools/walking/audit.py "$d/review.json" app/gtfs.json
```

The offline command writes review.json and boarding.json. Neither file is a rider routing source. Keep graph.json as the OSM-only baseline. The stop report retains the schedule digest and each stop ID, candidate OSM platform IDs, corresponding bus relation IDs, name, side, offset and nearest non-crossing segment. Distances printed by boarding.py are from the schedule pin to the largest component. In the report, offsetM is the distance from pin to platform and pathGapM is from platform to path.

A map match requires one distinct Rutgers bus platform with the expected name or reviewed alias, a matching local_ref for directional stops, at least one route in common and an offset within 50 m. The 80 m candidate radius and 50 m review threshold are screening choices. OSM route membership can be outdated and only corroborates identity. It cannot determine active service. A sharedNode requires the same OSM node ID on a retained path. A nearby segment alone never creates a boarding edge.

### Evidence and remaining checks

Both schedules in 3D.6B yielded 23 unique map matches across 26 campus stops. Four have shared nodes (Stadium West Lot, Rodkin, SoCam northbound and HELIX H-1). The other 19 need final pedestrian connections checked at the stop. No curb is field verified. The off-campus Knightsbridge stop is outside this study.

- Hill Center uses distinct OSM nodes 3961895720 northbound and 12202304648 southbound. The nearer node to both schedule pins is southbound.
- Werblin has two candidate platforms for one schedule stop. OSM associates route A with southbound 12082092896 and H with northbound 12216536959. Check current stop signs before assigning a side.
- RWJMS Research Tower has a candidate labeled RBHS (13956025084). Verify the exact pickup point.
- Student Activities Center southbound (12244378050) matches the direction but sits about 64 m from the schedule pin. Check the stop sign and current curb location.

Seven inferred footways add 39 segments totaling about 549 m to the separate review graph. Negative IDs belong to the local overlay. The fixed PBF digest prevents automatic reuse on newer topology. The paths were traced from [NJ Office of GIS 2025 six-inch imagery](https://www.nj.gov/njgin/edata/imagery/index.shtml) using the [state grid](https://www.arcgis.com/home/item.html?id=e43cb2709a154410a357ddd6f041e393). Geometry is approximate. Tree cover, curb transitions, ramps, gates, work zones and current public access require on-site checks.

- Rodkin, H8D11_NW and H8D11_SW. Follow the west side of Scarlet Knight Way to the existing Sutphen Road crossing (way 1464045678), then approach the stadium plaza. No shortcut across Fitch Road.
- Red Oak Lane, H9B4_SE. Trace the sidewalk beside the shelter to the marked crossing at Lipman Drive, then the north sidewalk and campus path. Check the shelter approach and the path junction under trees.
- Lipman Hall and Biel Road, H9B4_SE and I9A1_SW. Follow the outer sidewalk around the Lipman bend to the mapped crossing at node 13670515953. This joins the existing Cook network.

The number of schedule points within 25 m of the largest component rises from 22 to 26. Rodkin, Red Oak Lane, Lipman Hall and Biel Road now measure 2.0, 3.8, 7.0 and 5.6 m respectively. This measures map connectivity only. Keep inferred paths out of rider directions pending review.

## Offline walking routes (3D.6D)

Use the local files from 3D.6B and 3D.6C. The router takes **walking graph node IDs**. It does not pick an entrance, snap GPS coordinates, or attach a GTFS stop to a curb. Examples use pedestrian nodes near Livingston Plaza, the Student Center and the Quads.

```sh
d=.preview/walk
uv run --python 3.11 python tools/walking/routing.py "$d/graph.json" 5708511626 4728705479
uv run --python 3.11 python tools/walking/routing.py "$d/graph.json" 5708511626 4728705479 2581973632 --algorithm dijkstra --optimize time
uv run --python 3.11 python tools/walking/check_routes.py "$d"
uv run --python 3.11 python -m unittest discover -s tools/walking
```

Reuse Router for repeated queries on one graph and speed profile. A* targets one destination. Dijkstra resolves multiple destinations from one origin in a single search. Both respect edge direction and return ordered nodes, traversed way IDs, WGS84 [longitude, latitude] coordinates, metres, estimated seconds and flags for steps and inferred links. A known disconnected destination returns null. Unknown or excluded endpoints cause an error. Even on review.json inferred edges are disabled unless explicitly enabled with --allow-inferred. Keep this option for offline research.

The default objective minimizes distance and breaks ties by time. The time objective reverses those priorities. Costs use integer millimetres and travel times rounded up to milliseconds per segment. A* scales straight-line separation by the smallest observed ratio of segment length to projected span, then divides by the maximum profile speed for the time objective. This keeps the heuristic conservative even on short edges with rounded lengths.

Default assumptions are 1.35 m/s walking and 0.75 m/s on mapped steps, adjustable with --speed and --stairs. These are uncalibrated estimates. They exclude crossing waits, grade, congestion, weather and movement beyond the selected nodes. Neither mode establishes accessibility or physical walking times.

### Five-campus check

The December 20 extract produced the following shortest paths between sample nodes near each landmark. These examples use only the baseline network.

| Campus | Sample path | Distance | Estimated walk |
| --- | --- | ---: | ---: |
| Livingston | Plaza to Student Center | 206 m | 2 min 33 s |
| Busch | Student Center to Science Building | 694 m | 8 min 34 s |
| College Avenue | Student Center to The Yard | 526 m | 6 min 30 s |
| Douglass | College Hall to Gibbons | 820 m | 10 min 7 s |
| Cook | Lipman Hall to Biel Road | 457 m | 5 min 39 s |

check_routes.py checks both objectives in both directions, validates edge sequences and totals, and compares solver results. For each objective, 74 of 132 ordered pairs were connected among 12 baseline nodes. The 58 unreachable pairs include trips across disconnected Cook and Rodkin components. Loading the review graph with default settings gave the same results. With the inferred approaches enabled and the Red Oak approach added, all 156 ordered pairs were connected, including 82 that relied on inferred geometry. These samples exercise known gaps and do not measure overall campus coverage.

## Walking performance and validation (3D.6E)

Run from transit in a fresh process. The benchmark alternates solver order on the five 3D.6D paths and their reverses. It validates costs before aggregating. The multi-target pass queries the other nine nodes, including disconnected destinations.

```sh
uv run --python 3.11 python tools/walking/benchmark.py .preview/walk/graph.json --repeats 20
```

Local Apple M2, Python 3.11.18, December 20 New Jersey time. The 3,104,132-byte graph took 47.60 ms to load and validate, then 40.58 ms to index. Peak RSS for the whole process was 66.45 MiB. These figures describe the offline reference implementation.

| Query | Runs | Median | p95 |
| --- | ---: | ---: | ---: |
| A* single destination | 200 | 0.090 ms | 0.349 ms |
| Dijkstra single destination | 200 | 0.500 ms | 0.931 ms |
| Dijkstra nine destinations | 200 | 20.189 ms | 36.765 ms |

Recomputing the same five geometries with WGS84 latitude-dependent metre scales instead of the graph's spherical approximation changed each length by at most 0.94 m. This checks numerical agreement only. The routes and speeds still need physical validation. For a measured walk, record the matching graph endpoint IDs, independently measured distance and elapsed time including waits in a private CSV with header `from,to,metres,seconds`. Add `--observations .preview/walk/measured.csv` to the command. The report gives signed bias (estimate minus observation) and absolute errors, or null when no field data is supplied. No location history is required.

### 3D.6F and H · walking previews and buildings

Regenerate the private browser index from the reviewed New Jersey extract and **baseline** graph, area and boarding audit above. No review-only shortcuts or student locations are included.

```sh
uv run --python 3.11 tools/walking/export_web.py .preview/walk
node scripts/check-walk-web.mjs
```

Search → Plan a trip opens the on-device planner. Choose a starting place or use a current location fix. Selecting a building in Search or requesting directions from the expanded stop board also opens it. Map previews use the existing basemap and attribution. Closing them restores the route tracker. The ignored public/walking-v1.json file loads on demand in the private build. Failure leaves the tracker usable. Retain © OpenStreetMap contributors and ODbL attribution and review distribution requirements before sharing data.

The reviewed export contains 349 searchable building footprints across five campuses (335 distinct names, 34 with a mapped shared entrance node) and 22 matched stop approaches. Repeated names have building numbers or relative map labels. Point labels describe the selected outdoor paths, without assigning official wings. Other building points come from the nearby outside path, within 35 m, and stop paths end within 12 m of the matched platform. These are approximate endpoints. Straight-line gaps are excluded from the path and walking time. GPS fixes need accuracy within 45 m and a mapped segment within 35 m. A* and multi-target Dijkstra agree on all 462 ordered stop pairs, 218 connected and 244 without a path in this extract. Never bridge a gap with a straight-line direction. Travel times use the 3D.6D speed assumptions. Neither road crossings nor building access have been field-verified. The index is 417,321 bytes gzipped locally. No renderer, AWS or provider polls are involved in generation or route calculation.

For 27 isolated building approaches, the index also records a separate outdoor path within 35 m of the footprint on a component with a matched stop. The planner labels these alternatives, never routes between disconnected points and keeps the original local path when available. In a two-way check, **312 of 349** footprints reached at least one stop within the 15-minute access limit including the gap allowance. Livingston had 27/28, Busch 90/104, College Avenue 102/102, Douglass 48/61 and Cook 45/54. The other 37 are outside that limit or disconnected. These counts refer only to the exported map, with no claim of a usable door, curb or real-world walking time.

### Private planner data · 3D.6G through 3D.8

The importer writes an additional ignored public/timetable-v1.json for the same schedule digest. It retains service dates after exceptions, ordered calls, pickup/drop-off eligibility, and Eastern service seconds through the following day. Re-run the importer with the reviewed local archive when upgrading an earlier checkout. The tracker schedule, IDs and shapes remain unchanged. A second build context can include the reviewed walking-v1.json alongside candidate.zip in .gtfs/reviewed. Only those two named inputs are consumed, and the archive stays out of the runtime image. Synthetic builds get neither real asset. Keep the HTTP origin private. The proxy allows the two exact data paths and /api/planning in addition to the existing routes.

GET /api/planning uses only the version-matched shared arrival snapshot. It coalesces reads for one second, removes vehicle details and groups up to 90 minutes of future calls by trip and service date. It takes no parameters and returns 503 if the shared feed is unavailable. A call comprises a stop index, sequence (−1 when absent), arrival and observation timestamp. Explicit cancellations and skipped calls in the existing TripUpdates are separate, short-lived notices. Missing updates, delays and missing buses never count as cancellations. This provides limited disruption coverage. No separate Service Alerts feed is collected. Full planning notices remain off existing stop-specific SSE and polling responses. All calls and notices still age out after 90 seconds. No new upstream requests, accounts or user history.

### Catchable departures and journey engine · 3D.6G, I and 3D.7

The renderer-independent TypeScript engine uses Eastern service dates including previous-day trips, exact GTFS call order and a three-hour horizon. A* or directed Dijkstra connects stops and approximate building approaches. Direct walks are bounded to one hour on paths. Each access or egress walk is limited to 15 minutes including a conservative allowance of one second per metre of unmapped endpoint gap. A rider already at a specific stop can select it without a walking match. Reserve one minute before boarding and two minutes for a transfer at the **same stop ID**. There is no inferred through-ride, arbitrary road crossing, guaranteed connection, fare or accessibility claim.

A two-round search compares walking, one bus, and two buses with access, waiting, transfer and final walk. Depart-now favors earliest arrival. Arrive-by favors latest feasible departure. Ties favor fewer rides and less walking. A live boarding deadline is a fresh TripShot arrival, never an assumed dwell extension. A matching forecast requires the timetable digest, trip, stop, and the correct visit when repeated. Check the service date when provided and reject events more than 90 minutes from schedule. Positive delay can affect the estimated downstream arrival, never extend an unconfirmed boarding deadline. Cancellation and skipped-call records exclude affected trips or visits.

Run `node scripts/check-journeys.mjs` after both local exports. Optionally supply a staged import folder followed by ISO instants. The two saved snapshots each passed all 702 ordered stop pairs at three instants (4,212 queries). On the December 18 noon Eastern replay the first import selected 55 walks, 331 direct rides and 216 transfers. For 100 pairs no itinerary met the limits. The p95 query took 3.28 ms on the local M2 after service expansion, without browser rendering. A separate exhaustive small-network comparison covers both objectives. All 38 shape variants align monotonically. REXL passes about 54 m from the Livingston Student Center stop in the imported geometry, so the route line and stop can diverge. These are schedule replays and geometry checks, with no claim of field timing accuracy.

The replay also checks Rutgers Business School, Busch Student Center, Scott Hall, Douglass Student Center and Cook Student Center. It evaluates all 20 directed pairs at the same three instants in both time modes, comparing feasible windows and the actual direction of the access and egress paths. Both archived schedules found a trip in each of those 240 additional searches. The map is incomplete between the Douglass and Cook student centers. When a bus option exists between mapped endpoints within 1 km of each other but no direct walk is found, the app calls out the gap. Proximity never creates a route or a time estimate. Two consecutive legs using the same route code remain separate scheduled trips unless through-service can be confirmed.

### Using directions without changing the compact tracker

Open Search → Plan a trip, or select a building. Choose endpoints and Leave now, Depart at or Arrive by. Times are Eastern. The best itinerary and alternatives show each walk, boarding stop, transfer, and drop-off. Show trip on map clips the actual route variant between the chosen visits and draws walking paths separately. Tap the lower handle to return to updated details. The map preview is a snapshot of the selected path. It shows the boarding or transfer stop and marks the change at its GTFS coordinates. Return to details for updated times.

The expanded arrival board and bus details include Compare departures (Can I catch it? with location). The comparison checks upcoming boarding opportunities against the chosen origin, including a later feasible departure if the first one is tight. It never treats an unreported call as a TripShot prediction. Manual origins work without GPS. While estimates are needed, visible planners share one private /api/planning read every 15 seconds. No destination, class details or coordinates are sent there. Stale or mismatched data falls back to labeled scheduled times. The optional files and planner module stay off the normal opening path.

### 3D.8 · opt-in favorites, class trips and reminders

- In **Search**, star a route, stop or building. **Saved trips and classes** opens Favorites, Classes or Alerts in the expanded sheet. In Directions choose **Save trip** or **Add class**. The first saved trip is a morning suggestion, reversed after noon Eastern when both endpoints are fixed. The next class takes priority near its start. Selecting a saved stop or route restores the existing tracker.
- Add or edit a meeting time, days, date range and destination. The arrival goal is five minutes before class. A saved “My location” requests a current fix without storing a coordinate. A fixed origin works without GPS. The browser stores confirmed records on this device in rulive-transit-local-v1. If storage is blocked, changes remain in the current tab only.
- **Import calendar** previews local .ics files up to 1 MiB and 500 events. It accepts single meetings and bounded weekly series in Eastern or floating local time, UTC single meetings, BYDAY, COUNT or UNTIL and EXDATE. Unsupported time zones, revisions, all-day events, cancellations and unsupported recurrences are skipped. Check each place and time before saving. No calendar file, room text, GPS or class details are submitted to the planning service. This is a subset of [iCalendar](https://www.rfc-editor.org/rfc/rfc5545).
- Leave reminders and favorite route or stop service changes are opt-in. A leave message requires an estimated feasible trip with less than a minute to spare before leaving. In-app banners appear on the map, with optional browser notifications after permission. The page must be visible. **Export leave reminder** downloads a single, fixed calendar event with an alarm for the next departure. Import and alert delivery depend on the calendar app. The file does not track revised predictions. No background push, account access or calendar sync is required.
- Planner data is shared across visible panels and reminders. Hidden tabs stop reading updates. With no active subscriptions, the opening map does not request the walking graph, timetable or planning API. Alerts cover the explicit TripUpdate records described above. The regular stop board remains independently scoped.
