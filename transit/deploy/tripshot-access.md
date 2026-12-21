# Private TripShot cutover

Pending as of December 20, 2026 in New Jersey. The deployed demo remains synthetic. A request was sent to Rutgers DOTS. An acknowledgement or ticket number does not grant access.

- [Rutgers Transportation](https://ipo.rutgers.edu/transportation/new-transit-tracking-tripshot) identifies the official rider service. The [TripShot terms](https://tripshot.com/terms-of-service) limit personal use and restrict copying and automated access in sections 4.1, 4.2 and 8.4. Whether separate feed terms authorize this integration remains unresolved.
- The [Transitland catalog](https://github.com/transitland/transitland-atlas/blob/main/feeds/tripshot.com.dmfr.json) lists the Rutgers static and real-time endpoints without a Rutgers-specific license. The previously downloaded archive has no license file. Public reachability alone does not establish permission.

## Scope requested

One noncommercial private server for the owner's devices. Store the schedule and route geometry from the Rutgers TripShot GTFS ZIP. Poll vehiclePosition and tripUpdate every 15 seconds each, cache current results for up to 90 seconds and show normalized positions and arrivals privately. No public service, alerts ingestion, historical storage or redistribution API.

## Before enabling the worker

1. Obtain applicable feed terms or written authorization from the responsible provider. Verify schedule storage, refresh and polling limits, attribution, caching and display. Confirm whether separate TripShot approval is needed. Keep correspondence and credentials outside Git.
2. Compare the approved scope with the worker, Redis expiry and UI. Resolve any differences before enabling downloads or collection. Restrict Tailscale access to approved devices.
3. Follow the [reviewed schedule build](../README.md#optional-approved-schedule-build). Verify the exact digest, effective dates, stop coverage and rollback image. Preserve the private tunnel and HTTPS settings. Never run a second collector during the switch.
4. Verify monitor readiness, matching schedule versions, fresh GPS and ETA timestamps, route selection and private HTTPS on the phone. Compare an active route with the official app during service. Distinguish empty service from an outage. Never substitute simulated results for missing live observations.
5. If validation fails, stop collection. Restore only the explicitly labeled demo using the original synthetic Compose configuration and verify the DEMO label before reuse.
