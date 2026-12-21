# Private transit operations

The rider link on port 443 stays unchanged. Open the same Tailscale HTTPS name on port 8443 with the trailing slash. Anyone authorized on the tailnet to reach that port can see the dashboard. Limit tailnet access accordingly. No Lightsail port or public DNS changes are required.

The systemd watchdog runs independently of the application. It uses the host Docker CLI with privileged access. Only install reviewed files owned by root. Tailscale Serve publishes just the static public directory. No privileged HTTP handler, Docker socket, or raw diagnostic endpoints are exposed.

## Reading the dashboard

Every 15 seconds the host samples container liveness, the existing monitor, Redis memory, Linux CPU, RAM, disk and uptime. The latency probe reads the private loopback vehicle endpoint through the shared cache. It measures one local request, excluding cellular and TLS latency. Stream count measures SSE connections, not unique people. Feed ages refer to provider headers at sample time. A fresh empty feed is valid. There are no additional provider polls.

The chart keeps one hour of aggregate samples. Amber means at least one issue in that minute. Gray means no sample. A sample older than 50 seconds clears the current readings. Check the viewing device clock if samples look stale. The dashboard and journal report transitions and recovery requests. The latest 20 events survive a restart. There is no external notification channel. A host outage takes the dashboard offline too.

## Install or pin a new release

After verifying the private stack and digest, copy the files under deploy/ops to a staging folder on the host. Run from that folder. Stop the old watchdog before changing releases. Keep the rider service running during an observer upgrade.

```sh
sudo install -d -m 755 /opt/rulive-watch /var/lib/rulive-watch/public
sudo install -m 644 watch.py pin.py /opt/rulive-watch/
sudo install -m 644 index.html /var/lib/rulive-watch/public/
sudo install -m 644 rulive-watch.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl stop rulive-watch
sudo python3 -E -s -B /opt/rulive-watch/pin.py "${GTFS_SHA256:?}" "${ABSOLUTE_TRANSIT_DIR:?}"
sudo systemctl enable --now rulive-watch
sudo journalctl -u rulive-watch -n 10
sudo tailscale serve --bg --https=8443 /var/lib/rulive-watch/public
sudo tailscale serve status
```

Confirm both ports say tailnet only. Check the dashboard sample time, check both feeds with scripts/check-live.mjs and confirm release.json returns 404 on port 8443. Pinning cannot clear a denial lock.

## Recovery and maintenance

**Before stopping a container on purpose**, run `sudo systemctl disable --now rulive-watch`. A stopped container is otherwise treated as a failure. To remove the dashboard use `sudo tailscale serve --https=8443 off`. Leave port 443 alone. Stopping the watchdog does not stop collection. Follow [the live rollback procedure](tripshot-access.md) to stop collection or restore the demo.

* The watchdog starts at boot and addresses only pinned container IDs. Removed or recreated containers require explicit re-pinning. Never pin the synthetic fallback.
* An exited process gets a start request. An unhealthy process gets a restart after Docker liveness checks fail. A replaced gateway network namespace triggers a restart for each disconnected sibling. Recovery attempts are serialized, spaced at least 60 seconds apart per service and limited to three per service per 15 minutes. Docker's separate unless-stopped policy remains active on Redis and the gateway.
* A stale feed, rate limit, or upstream outage uses the worker's existing backoff. A sampled 401 or 403 creates /var/lib/rulive-watch/denied and stops the worker. Review access before clearing that file. The monitor cannot see a denial if the worker dies before it reports the error.
* Check `sudo journalctl -u rulive-watch --since '30 minutes ago'` and container logs if recovery fails. High RAM or disk use at 90% triggers a warning. No data is deleted automatically.
* Test with `python3 -B deploy/ops/test_watch.py`. Run disruptive drills only on a separate synthetic stack. Verify a real HTTP 200 through the gateway after stopping and recovering Redis, the API, web, worker and gateway. Internal health alone can miss a disconnected network namespace.

## Verify a private planner release

Build the committed source bundle in a new private directory. The bundle omits the live Compose override, schedule and walking index. Stage the reviewed override separately. Reuse the host's verified candidate.zip and retrieval time and place the reviewed walking-v1.json beside it in .gtfs/reviewed. Check both input hashes before building. A schedule digest can span multiple application versions. Preserve the previous web, worker and API image IDs separately before replacing the schedule tag.

Check the old monitor and denial lock before switching. Disable the watchdog, stop the previous stack before starting the new collector, and verify all five container health checks. Pin the new release and re-enable recovery as above. Confirm both the actual homepage and the two data files respond through the gateway. The gateway's /live alone can succeed while the web process is starting.

Use the existing private tunnel or set RULIVE_DEMO_HOST to the private Serve hostname. The synthetic tunnel helper expects demo data. For a live release, use the direct loopback SSH forwarding command in [the rehearsal guide](aws-rehearsal.md). From transit with Playwright browsers installed, run the following checks against the approved live schedule during service from Livingston Plaza to Scott Hall.

```sh
node scripts/check-live.mjs "${GTFS_SHA256:?}"
node scripts/check-live-planner.mjs "${GTFS_SHA256:?}"
```

The first checks for advancing positions and arrivals. The second uses disposable mobile Chromium and WebKit profiles, checks that the planner assets load on demand, compares timetable and prediction versions, opens a map preview and restores a saved trip. It uses a fixed origin and the shared feed. Run a separate physical phone check with Tailscale and Safari location access.
