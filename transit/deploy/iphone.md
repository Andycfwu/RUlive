# Private iPhone access

For a current installation, use the private HTTPS root for service and `/lx-test` for the isolated simulation. The initial host setup below describes the earlier synthetic rehearsal.

## Private Livingston buildings and terrain (3D.7J)

1. Stage and check the [private derivatives](../README.md#livingston-buildings-and-terrain-3d7j). From `transit` run `node --experimental-strip-types scripts/check-landmarks.mjs --package`. This creates a separate, ignored archive of 55 verified binary files, including the terrain index and 43 cells. Keep it off GitHub. Preserve the preceding image, working directory, restricted environment, fleet guards and schedule for rollback.
2. Transfer the verified archive only to the private host. Check its printed SHA-256 and extract into the new release's `transit/public` directory. The resulting `public/rulive` directory must be readable by the non-root Nginx user. Use a fresh directory and leave the parent release private. Only the edge service mounts the directory, read-only. Use the approved Compose override from the same commit. The existing public firewall and Tailscale Serve settings stay unchanged.
3. Switch the stack using the existing single-worker procedure and [pin the watchdog](operations.md#install-or-pin-a-new-release). Through the local operator tunnel run `node --experimental-strip-types scripts/check-landmarks.mjs --served` to verify every response, digest, private cache policy and encoding. The edge compresses 53 files. Two boundary cells below its 512-byte threshold retain their exact original lengths. Check that the directory, raw models and other filenames return 404. Verify the shared feed, planner and dashboard.
4. In Safari follow a matched vehicle near Livingston Plaza. Use `/lx-test` if service is elsewhere. Check that the wheels meet the road at the Plaza, the walks and curbs line up, and shadows follow the grade. Check the three apartments, rotate until a building is between you and the bus, pan toward the Student Center, Dining Commons and Business School, switch appearances and return to the overview. Zoom out through the terrain transition. Confirm that no campus files download on initial overview and that the route and controls still work if an optional tile is unavailable. Repeat over cellular for several minutes. Watch for stutters, unexpected reloads, heat or stuck covers. Phone performance requires a physical device check.

## Initial synthetic host setup

The Ohio host runs the synthetic app on 127.0.0.1:4189. Tailscale Serve can proxy that address to port 443 within the tailnet. Keep public web ports closed and leave the SSH rule restricted. No app code, public DNS zone or domain purchase is needed. The [Tailscale HTTPS guide](https://tailscale.com/docs/how-to/set-up-https-certificates) explains public certificate logging. Keep the machine name generic. Anyone allowed by the tailnet's access policy can reach the service. Use a personal tailnet or a narrowly scoped access policy.

## Initial synthetic test on the phone

1. Sign in to the Tailscale iPhone app on the same tailnet as bus-demo, allow the VPN profile and connect.
2. Open the full HTTPS address shown by the operator in Safari. Check the DEMO label. Select LX, open the board and switch themes. Allow location only if desired. The stops, positions and times are simulated.
3. Turn off Wi-Fi and reload over cellular with Tailscale connected. No laptop tunnel or private certificate installation is required. If the page fails, check the VPN, MagicDNS, device approval, key expiry and access rules. Never bypass a certificate warning.

## Operator setup

From transit use `ssh -F .preview/ohio/config rulive-ohio` on the original Mac. Check `tailscale status` and `sudo tailscale serve status --json` on the server. Use the dedicated synthetic host only. In userspace networking mode keep Tailscale SSH, route acceptance and DNS replacement disabled. Do not enable Funnel, exit-node functionality or subnet routing.

Once the owner has enrolled the machine, verify the upstream shows synthetic GPS, then configure [private HTTPS](https://tailscale.com/docs/reference/tailscale-cli/serve) on the host.

```sh
curl -fsS http://127.0.0.1:4189/api/vehicles | python3 -c 'import json,sys; assert json.load(sys.stdin)["version"]=="synthetic"'
sudo tailscale serve --bg --https=443 http://127.0.0.1:4189
sudo tailscale serve status
```

Follow any HTTPS enablement prompt in the owner's Tailscale admin console. The status output supplies the URL. Keep the real hostname and enrollment links out of Git. To disable only this mapping use `sudo tailscale serve --https=443 off`. This leaves the private SSH tunnel path available and does not end Lightsail billing.

## Verification from an enrolled client

On a development machine connected to the same tailnet, enter the full DNS name without the scheme or trailing slash. Use the normal local Playwright installation.

```sh
export RULIVE_DEMO_HOST=bus-demo.example.ts.net
node scripts/check-stack.mjs
node scripts/check-demo-mobile.mjs
unset RULIVE_DEMO_HOST
```

The example name is a placeholder. With the variable unset, these checks use the Mac's local SSH tunnel. Passing the local tunnel check alone does not verify iPhone access.

## Private LX test (3D.7F)

Open `/lx-test` on the private HTTPS host to follow a **simulated** LX on the imported route near Livingston Plaza. Pan to release, tap the simulation label to follow again, and switch themes. The test runs on the device without GPS, live API calls or a second collector. It still loads map tiles. Use the root URL for real service. As of 3D.7G, tap a route-matched bus on any service, including All Campus, to follow it in 3D. Its route sign follows the feed. The Axess body is illustrative.

Before switching releases, check the schedule and walking graph, preserve the preceding image, stop the watchdog and stop the preceding collector. Keep `TRANSIT_DISABLE_FLEET=yes` in the private release.env while long-term fleet retention is pending separate review. This skips the worker's identity registry without changing vehicle and arrival polling. Verify worker health reports fleet disabled. Re-pin the watchdog per [operations](operations.md) after all five services pass health checks.
