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
