# Rutgers bus models · 3D.7D and 3D.7H

Run from transit/tools/axess with Node 24 and the transit dependencies installed. The tool uses the parent Three.js and Playwright installations. The rider map generates geometry on demand and paints the active route and eligible reported label. The standalone viewer and generated files stay local.

1. Run `npm ci` here. Set `CHROME_PATH` to a local Chromium executable if the Playwright default is unavailable.
2. Run `npm test` to build, validate and render both versions. Run `npm run build -- 2742 "SUMMER 1"` for the photographed sign. Each build replaces its own GLB and HTML and refreshes that detail level's four PNG views.
3. Open `../../.preview/axess/axess-2742-LX.html` locally. Drag to orbit and scroll or pinch to zoom. The GLB, texture and viewer are embedded. For the lighter version use the `-compact` suffix. Generated files remain local under the repository's source-only convention.

The validator checks each binary before Three.js loads it back from the standalone viewer. The build checks metadata, texture size, wheelbase, ground contact, offline orbit controls, a 1 MiB limit and a 12,000 triangle limit. These are asset checks. Sustained phone performance needs separate testing.

## Fleet viewer and verification

Run `node verify-fleet.mjs` here or use the full `npm test`. Open `../../.preview/axess/fleet.html` for the independent offline gallery. The selector covers every candidate exterior and the generic fallback. Drag, pinch, or choose a camera preset. The example signs are illustrative. The gallery makes no API calls. The same check writes a local comparison sheet, compact GLBs, triangle counts and bounds. A release contains only the procedural sources used by the map.

The viewer and map use the same mesh generator and compact textures. The tests validate wheel contact, axle positions, dimensions, alternating model selection, route and number metadata, and the glTF files with the Khronos validator. The electric reference has a raised battery fairing with side lettering and no exhaust. The diesel has a lower roof, a side sweep and rectangular lamps. The New Flyer has a curved front, sloping headlamps and separate paint for the three numbered examples. The shorter E-Z Rider has a smaller wheelbase and a single modeled entrance. Lengths outside the original Axess specification, opposite sides, roofs, undercarriages and rear equipment are estimates.

## Exterior evidence

[Philadelphia Transit Vehicles](https://philadelphiatransitvehicles.info/rutgers-campus-buses/) and the [community fleet table](https://en.wikipedia.org/wiki/Rutgers_Campus_Buses#Fleet) support the candidate ranges. The 2026 manufacturer field differs between rosters. Disputed numbers stay generic. The references below document one date and visible side only. No photograph, telemetry or third-party model is included in these assets.

- [4055E on LX](https://commons.wikimedia.org/wiki/File:Rutgers_4055E.jpg) supplies the electric design. A numeric 4057 or 4058 report is only a possible match to its E-suffix counterpart. The model preserves the reported label.
- The [2501](https://commons.wikimedia.org/wiki/File:Rutgers_University_bus_2501.jpg) finish looks silver in shade. Metallic paint is unconfirmed. The [2503](https://commons.wikimedia.org/wiki/File:Rutgers_University_bus_2503.jpg) panel and [2309](https://commons.wikimedia.org/wiki/File:XD40_Bus_2309.jpg) stripes are individual examples.
- [12491](https://commons.wikimedia.org/wiki/File:Rutgers_University_bus_12491.jpg) supplies the Gillig diesel reference. [2952](https://commons.wikimedia.org/wiki/File:Knightbridge_Shuttle.jpg) alone receives the blue shuttle finish.

## Axess evidence and interpretation

- [Mateowil's July 2026 driver-side photograph](https://commons.wikimedia.org/wiki/File:2026_ENC_Axess.jpg) shows 2742 on Summer 1. LX is illustrative. Fleet number and route are build parameters. Never use this example to identify a live assignment.
- [JLiu1596's September 2026 door-side photograph](https://commons.wikimedia.org/wiki/File:Rutgers_University_bus_2695.jpg) shows an earlier Axess. Both reference photographs are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The texture uses original procedural artwork. No photo pixels or TripShot records are bundled.
- [Axess specifications, p. 132](https://nvta.ca.gov/wp-content/uploads/2023/11/NVTA-11-15-23-Agenda-Packet.pdf#page=132) give 481.5 inches body length, 102 width, 275 wheelbase and 94 front overhang. The listed overhangs plus wheelbase exceed body length, so the model derives rear overhang from length. Dimensions are family references. The rear, HVAC, door spacing, tread, lettering and accessories are approximations. Windows are opaque and doors are painted.
- The root Axess40 uses metres, Y up, nose along negative Z. Place its origin at the road below the body midpoint. The four wheel nodes have axle-centered pivots. Apply spin about the parent's X axis. Coachwork carries the atlas and Fittings carries vertex colors. The compact export halves the texture dimensions and removes grille bars and small wheel details. The app and feed remain independent.
