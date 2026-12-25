# Axess 40-foot LX model · 3D.7D

Run from transit/tools/axess with Node 24 and the transit dependencies installed. The tool uses the parent Three.js and Playwright installations. The rider map loads the compact procedural model on demand with the current route sign and blank fleet number. The standalone viewer and generated files stay local.

1. Run `npm ci` here. Set `CHROME_PATH` to a local Chromium executable if the Playwright default is unavailable.
2. Run `npm test` to build, validate and render both versions. Run `npm run build -- 2742 "SUMMER 1"` for the photographed sign. Each build replaces its own GLB and HTML and refreshes that detail level's four PNG views.
3. Open `../../.preview/axess/axess-2742-LX.html` locally. Drag to orbit and scroll or pinch to zoom. The GLB, texture and viewer are embedded. For the lighter version use the `-compact` suffix. Generated files remain local under the repository's source-only convention.

The validator checks each binary before Three.js loads it back from the standalone viewer. The build checks metadata, texture size, wheelbase, ground contact, offline orbit controls, a 1 MiB limit and a 12,000 triangle limit. These are asset checks. Sustained phone performance needs separate testing.

## Evidence and interpretation

- [Mateowil's July 2026 driver-side photograph](https://commons.wikimedia.org/wiki/File:2026_ENC_Axess.jpg) shows 2742 on Summer 1. LX is illustrative. Fleet number and route are build parameters. Never use this example to identify a live assignment.
- [JLiu1596's September 2026 door-side photograph](https://commons.wikimedia.org/wiki/File:Rutgers_University_bus_2695.jpg) shows an earlier Axess. Both reference photographs are [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The texture uses original procedural artwork. No photo pixels or TripShot records are bundled.
- [Axess specifications, p. 132](https://nvta.ca.gov/wp-content/uploads/2023/11/NVTA-11-15-23-Agenda-Packet.pdf#page=132) give 481.5 inches body length, 102 width, 275 wheelbase and 94 front overhang. The listed overhangs plus wheelbase exceed body length, so the model derives rear overhang from length. Dimensions are family references. The rear, HVAC, door spacing, tread, lettering and accessories are approximations. Windows are opaque and doors are painted.
- The root Axess40 uses metres, Y up, nose along negative Z. Place its origin at the road below the body midpoint. The four wheel nodes have axle-centered pivots. Apply spin about the parent's X axis. Coachwork carries the atlas and Fittings carries vertex colors. The compact export halves the texture dimensions and removes grille bars and small wheel details. The app and feed remain independent.
