# 3D.5G.3 · Rider comparison

On Sunday, December 20, 2026, around 10:11–10:15 PM Eastern, we compared the [official web tracker](https://rutgers.tripshot.com/) linked by [Rutgers DOTS](https://ipo.rutgers.edu/transportation/buses/nb) with the private Ohio deployment over the SSH tunnel. Only Weekend 1 and Weekend 2 appeared on the official route list. The sample covers these routes, the browser UI and the deployed shared cache. Both apps depend on TripShot. Agreement cannot establish physical arrival accuracy.

## Findings

* All seven official vehicle numbers appeared on the same RuLive routes, three on Weekend 1 and four on Weekend 2. Selecting each route isolated the expected set. No extra vehicle was observed.
* All 22 selected ETA readings fell in the same displayed clock minute as the comparable RuLive timestamp. These include repeat checks of 13 vehicle, route and stop combinations. The largest offset from the **start** of the displayed minute was 57 seconds. TripShot did not expose the seconds in its rider view. Agreement within 30 seconds remains unverified.
* At College Avenue Student Center on Weekend 1 around 10:13:59, RuLive showed 17 and 38 minutes for TripShot's 10:31 and 10:52 PM predictions. The countdown drops fractional minutes. On Weekend 2 around 10:14:49 TripShot listed a delayed 10:49 PM arrival before an on-time 10:40 PM service. RuLive put the earlier predicted arrival first. A later 11 PM call also appeared in the longer RuLive list. Comparing by row index would misclassify these differences.
* The Weekend 2 Livingston Plaza stop list omitted a delayed call shown in the vehicle popup during the check. The popup ETA agreed with the feed. A displayed prediction does not guarantee the bus will arrive. Investigate very late trips separately before using them in routing.

### Prediction sample

Each row uses the preceding Ohio response, received 0.54–3.82 seconds before the observation. The underlying prediction headers were 8–19 seconds old at observation. Match the route and stop first, then use the vehicle's next call, checking scheduled trip links against the matching schedule where needed. Exclude “On Time” without an explicit ETA, ambiguous repeated calls and unmatched rows from minute comparisons.

| Eastern observation | Route | Matched minutes | Stops checked |
| --- | --- | ---: | --- |
| 10:11:11 | Weekend 1 | 7/7 | College Avenue Student Center, The Yard, Student Activities Center northbound, Red Oak Lane |
| 10:11:47 | Weekend 2 | 2/2 | College Avenue Student Center, The Yard |
| 10:11:58 | Weekend 2 | 1/1 | Red Oak Lane |
| 10:12:28 | Weekend 2 | 3/3 | Livingston Plaza, College Avenue Student Center, The Yard |
| 10:12:38 | Weekend 2 | 1/1 | Red Oak Lane |
| 10:13:39 | Weekend 1 | 2/2 | Livingston Plaza, Livingston Student Center |
| 10:13:58 | Weekend 1 | 6/6 | College Avenue Student Center, The Yard, Student Activities Center northbound |

### Rendered positions

Two paired views per route, 14 marker comparisons in total. Fit translation and uniform scale from six fixed stops on north-up maps. Use College Avenue Student Center, The Yard, Livingston Student Center, Quads, Red Oak Lane and Gibbons. The largest anchor residual was below one CSS pixel. The RuLive pin uses a bottom anchor with a five-pixel margin, so the map point is 20 pixels below the center of a 30-pixel button. Compare with the center of the official bus icon. At zoom 13 near 40.5 degrees north one pixel represents about 14.5 meters. The estimates below are rounded and sensitive to icon placement, sample timing and motion interpolation.

| Eastern observation | Route | Buses | Estimated separation range |
| --- | --- | ---: | ---: |
| 10:13:24 | Weekend 2 | 4 | 18–101 m |
| 10:13:39 | Weekend 1 | 3 | 26–208 m |
| 10:14:36 | Weekend 1 | 3 | 26–71 m |
| 10:14:48 | Weekend 2 | 4 | 37–54 m |

Median apparent separation was about 48 m. One moving Weekend 1 marker differed by roughly 210 m. Separately, an earlier Weekend 2 **cached GPS** point was roughly 370 m from its official marker at 19 seconds of age, then about 220 m at the next check. Those raw GPS spot checks use College Avenue Student Center as a single reference and are excluded from the rendered statistics. The observations cannot isolate provider lag from rendering differences. Repeat during peak weekday service with more moving buses, especially LX, before drawing fleet-wide conclusions.

## Repeat the comparison

Run from transit with the tunnel open and a live shared deployment. The tool only reads RuLive. It keeps a short in-memory buffer, samples every four seconds for up to four minutes, and does not download provider data directly or write payloads. Do not commit provider screenshots or raw traces.

```sh
node scripts/compare-rider.mjs 10035 27767 10038 10037 10071 10029
```

Wait for Ready. Record the UTC observation time in the official rider UI. Enter one JSON line within 80 seconds. Here is a **fictional format example**. Replace all observation values before use.

```json
{"at":"2026-01-01T00:00:00Z","route":"EXAMPLE","etas":[["10035","#007","2026-01-01T00:05:00Z"]]}
```

Use a string stop ID, # followed by the verified fleet label for its next visit, and the official ETA minute converted to UTC. A ride UUID without # is accepted only for a unique matching row. A matches count signals an unresolved observation. Never choose the prediction nearest the desired answer. Type quit to end early.

For GPS comparison add center as [longitude, latitude] of a known stop, zoom as the official map zoom and markers as [label, x, y] triples in CSS pixels relative to that stop, positive right and down. For UI comparison use the exported align(stops, markers, zoom, latitude) with [RuLive x, RuLive y, official x, official y] pairs. Compare only settled maps with verified vehicle identities. Run npm test for the synthetic regression cases.

## Marker catch-up follow-up

On December 20 Eastern, a 95-second comparison read only the Ohio shared vehicle cache. Both renderers received the same reports and the deployed schedule geometry. Seven distinct snapshots yielded 26 same-pattern updates with at least 10 m displacement and gaps no longer than 35 seconds. The average report was already 4.45 seconds old at observation. The average movement between observed coordinates was 106.93 m.

For each update, evaluate both motion states every 50 ms for a fixed 15-second window against the latest raw coordinate, holding the input constant within that window. Give each update equal weight. This isolates animation lag and includes the residual distance from snapping to the route. A new observation in the real app may retarget earlier.

| Metric | Previous renderer | Short catch-up |
| --- | ---: | ---: |
| Mean animation duration | 14.27 s | 1.79 s |
| Mean distance to received GPS over window | 51.96 m | 9.18 m |
| Mean distance to received GPS after 3 s | 85.25 m | 2.83 m |

The roughly 82% reduction applies to the window average in this sample. It does not measure ground truth, lag before receipt, or a new comparison with the official map. The marker can move faster during catch-up and then wait longer between reports. No future positions are predicted. The motion tests include a repeatable straight-road comparison with the prior 15-second linear interpolation.

## Official map recheck after the motion change

On Sunday, December 20, 2026 from 10:24 to 10:25 PM Eastern, we compared the deployed Ohio web client at `4b14ea9` with the [Rutgers TripShot web app](https://rutgers.tripshot.com/). We checked vehicle numbers in the official map popups. All seven vehicles were present on their respective routes. The tracker showed only Weekend 1 and Weekend 2. The eight paired map views produced 28 marker comparisons. Repeated readings of a bus are correlated.

### What riders saw

| Marker separation | Earlier web check | After deployment |
| --- | ---: | ---: |
| Paired marker readings | 14 | 28 |
| Median | 48 m | 37 m |
| Largest | 208 m | 209 m |

The observed median fell by 11 m (about 23%). The largest gap was effectively unchanged. This comparison spans different times and traffic conditions. At this zoom the median difference is under one map pixel, so the percentage alone is weak evidence of improvement.

### Comparing the two renderers at the same time

To isolate the effect of motion, a separate in-memory check passed each Ohio SSE vehicle update to both versions of [the motion code](../app/motion.ts), using the same receipt time and trip geometry. The baseline was verified against `8889b77` and the new version against `4b14ea9`. These are computed positions for both versions, separate from the directly observed browser positions above. No second TripShot collector ran.

At each official map observation, use the most recent preceding SSE state, evaluate each renderer at that instant, and project each result with offset() at zoom 13. Fit each set of fixed stops to the official map with align() as described above. Use the schedule coordinates for the models and actual rendered stop centers for the deployed UI. Match fleet labels before calculating separation. All anchor residuals were below 0.7 CSS pixels. TripShot icon centers and the RuLive bottom pin anchor are estimates. The source does not give an exact time for each official marker.

| Sample | Previous mean | Updated mean | Reduction |
| --- | ---: | ---: | ---: |
| All 28 readings | 102.8 m | 60.8 m | 41% |
| 20 readings with at least 10 m movement between GPS fixes | 129.4 m | 70.5 m | 45% |

For moving buses the modeled median fell from 125.5 m to 41.5 m. Two Weekend 2 vehicles remained stationary between fixes and account for the other eight observations. The new model and the deployed map had similar mean separation across all readings (60.8 m and 60.9 m). Distances are estimates rounded to metres before aggregation.

The table gives distances to the official marker in metres. Each row uses a consistent vehicle order across all three columns. Times are Eastern. Age is the rounded age of the RuLive vehicle reports, not the age of the TripShot screen.

| Time | Weekend route | Age | Deployed UI | Previous model | Updated model |
| --- | ---: | ---: | --- | --- | --- |
| 10:24:23 | 1 | 10 s | 41, 35, 23 | 86, 146, 55 | 36, 32, 25 |
| 10:24:31 | 1 | 18 s | 117, 209, 38 | 113, 207, 40 | 113, 207, 40 |
| 10:24:39 | 1 | 8 s | 64, 92, 42 | 173, 297, 53 | 59, 90, 45 |
| 10:24:51 | 1 | 7 s | 31, 27, 16 | 101, 173, 37 | 27, 22, 18 |
| 10:24:58 | 2 | 15 s | 34, 57, 37, 112 | 35, 75, 38, 129 | 35, 58, 38, 113 |
| 10:25:07 | 2 | 8 s | 34, 40, 37, 40 | 35, 105, 38, 158 | 35, 41, 38, 42 |
| 10:25:17 | 2 | 18 s | 34, 164, 37, 200 | 35, 166, 38, 204 | 35, 165, 38, 202 |
| 10:25:22 | 2 | 8 s | 34, 35, 37, 37 | 35, 122, 38, 147 | 35, 36, 38, 39 |

The largest gaps appeared when RuLive's latest reports were 18 seconds old and the official markers had advanced. Between 10:25:17 and 10:25:22 one gap dropped from about 200 m to 37 m after a fresh update. Both renderers had nearly converged to the same old fix before that update. Shorter animation cannot recover movement that has yet to reach the client.

This check measures map disagreement in metres. It does not establish time lag in seconds, physical location accuracy, native iOS behavior or weekday performance. The earlier 82% result measures distance to RuLive's own received GPS fix, a different benchmark. Repeat with weekday routes before generalizing.

## Bounded forward estimates

On December 20 Eastern we compared the previous catch-up renderer with a short, route-constrained estimate. A temporary local observer read the existing Ohio SSE stream in memory using the deployed schedule. The collector was unchanged. Neither renderer saw the subsequent fix before forming its estimate.

For each new vehicle timestamp, compare the previous two motion states at the new GPS acquisition time with the newly reported raw coordinate. Both states use the same GPS input and receipt time. Score only the same vehicle, route and pattern, with a positive interval up to 22 seconds, a previous projection, and a new acquisition after receipt of the prior report. The mean errors below cover only scored estimates. The other updates include stationary buses, warm-up and suppressed estimates.

| Weekend check | Candidate updates | Scored estimates | Closer to following fix | Previous mean error | Projected mean error |
| --- | ---: | ---: | ---: | ---: | ---: |
| Initial tuning, 185 seconds | 84 | 35 | 34 | 171.79 m | 137.53 m |
| Final version, 95 seconds | 42 | 4 | 4 | 154.79 m | 119.36 m |

The early run preceded the stale-estimate reset and a floating-point tolerance change. One estimate increased error by about 29 m. The observation windows overlap, so do not pool the samples. Only four estimates qualified in the final window. These are next-fix comparisons, not an independent measurement of ground truth, time lag or parity with the official map. Physical stops, slowdowns and detours between reports can cause overshoot. Repeat on weekday service before generalizing.

The controlled LX browser test uses fixture updates and checks that movement continues beyond catch-up without fallback requests and that reduced motion immediately restores the matched GPS point. The motion tests cover stop clearance, turns, route ends, stale reports, ambiguous matches and corrections. See [movement estimates](../README.md#conservative-movement-estimates) for limits.

## Official map recheck with prediction

On December 20, 2026, from 11:05 to 11:07 PM Eastern, we matched seven buses by fleet number and route across 15 views of the [official Rutgers TripShot web map](https://rutgers.tripshot.com/) and the private Ohio web app. The deployed markers had a **39 m median gap**, 49.8 m mean and 144 m maximum over 53 readings. The previous session had a 37 m median and 60.9 m mean. Traffic and update timing differed, so those two sessions alone cannot isolate prediction's effect.

### Same GPS reports, same official markers

A separate observer ran the catch-up renderer at c545376 and the prediction renderer at c3d682d side by side on the existing Ohio SSE stream with the deployed schedule. Both received each update at the same time. At each observation we evaluated both using only reports already received. We used the six-stop alignment method above at zoom 13. The observer kept motion history across route changes. The actual browser can have less history after switching routes, different update timing and slightly different marker anchors. The model columns therefore describe a controlled comparison, separate from the deployed screen readings.

| Sample | Previous mean | Prediction mean | Mean reduction | Median before → after |
| --- | ---: | ---: | ---: | ---: |
| All 53 readings | 50.3 m | 47.8 m | 5.0% | 38 → 38 m |
| 26 with at least 10 m movement | 62.7 m | 57.6 m | 8.2% | 43.5 → 43.5 m |
| 16 with a forward estimate available | 75.0 m | 67.5 m | 10.0% | 63 → 56.5 m |
| 35 vehicle fixes weighted equally | 50.4 m | 46.9 m | 6.9% | 38 → 38 m |

Prediction brought 10 readings closer, left 36 unchanged and moved 7 farther away. Six improved by more than 15 m and one worsened by more than 15 m. The largest improvement was 45 m on Weekend 1 and the largest regression was 34 m on Weekend 2. Only four buses qualified for forward estimates. A previous estimate can still affect catch-up after the next fix.

At about 14.5 m per official map pixel, the average gain was a fraction of a pixel. The reported alignment residual was below 0.7 pixels. The map captures were close in time but the exact age of each official marker is unknown. This small weekend sample suggests a modest mean improvement with no overall median change. It measures agreement with TripShot's web display. Physical accuracy, native iPhone behavior and weekday service remain unverified. Keep the current limits pending a longer weekday comparison.

### Derived observations

Each route has a fixed vehicle order across rows. Age is the shared GPS age in seconds for that row. Movement is the rounded distance from the previous report, with † marking a forward estimate available in the model. The final three columns give distances to the same official markers, rounded to metres before aggregation. To weight each fix equally, subtract age from the rounded observation second and average repeated readings for each route, vehicle slot and resulting GPS second.

| Time (PM ET) | Weekend | Age (s) | Movement (m) | Deployed (m) | Previous model (m) | Prediction model (m) |
| --- | ---: | ---: | --- | --- | --- | --- |
| 11:05:27.856 | 1 | 12 | 0, 72†, 131† | 39, 48, 106 | 36, 50, 102 | 36, 31, 69 |
| 11:05:37.880 | 1 | 6 | 0, 83, 205† | 39, 25, 68 | 36, 27, 63 | 36, 27, 56 |
| 11:05:45.776 | 1 | 14 | 0, 83, 205† | 39, 25, 68 | 36, 27, 63 | 36, 27, 44 |
| 11:05:49.361 | 1 | 2 | 0, 15, 260† | 39, 28, 133 | 36, 30, 129 | 36, 30, 110 |
| 11:05:52.891 | 1 | 6 | 0, 15, 260† | 39, 28, 42 | 36, 30, 34 | 36, 30, 42 |
| 11:06:09.361 | 1 | 9 | 0, 2, 205† | 39, 28, 81 | 36, 30, 109 | 36, 30, 75 |
| 11:06:16.541 | 2 | 17 | 52†, 101†, 0, 1 | 20, 21, 37, 40 | 19, 23, 38, 42 | 21, 57, 38, 42 |
| 11:06:19.901 | 2 | 6 | 48†, 80†, 0, 0 | 43, 101, 37, 40 | 44, 102, 38, 42 | 46, 104, 38, 42 |
| 11:06:25.682 | 2 | 12 | 48†, 80†, 0, 0 | 13, 144, 37, 40 | 14, 144, 38, 42 | 27, 135, 38, 42 |
| 11:06:29.797 | 2 | 16 | 48†, 80†, 0, 0 | 13, 144, 37, 40 | 14, 144, 38, 42 | 27, 135, 38, 42 |
| 11:06:34.237 | 2 | 5 | 29, 183, 0, 0 | 38, 109, 37, 40 | 39, 96, 38, 42 | 39, 83, 38, 42 |
| 11:06:49.450 | 2 | 3 | 55, 1, 0, 0 | 42, 35, 37, 40 | 43, 36, 38, 42 | 43, 36, 38, 42 |
| 11:06:53.294 | 2 | 7 | 55, 1, 0, 0 | 42, 35, 37, 40 | 43, 36, 38, 42 | 43, 36, 38, 42 |
| 11:07:06.653 | 2 | 8 | 64, 90, 0, 0 | 26, 65, 37, 40 | 28, 67, 38, 42 | 28, 67, 38, 42 |
| 11:07:14.816 | 1 | 16 | 0, 0, 186† | 39, 39, 141 | 36, 41, 146 | 36, 41, 101 |
