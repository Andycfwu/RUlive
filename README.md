# RuLive

An independent 3D campus reconstruction project for Rutgers–New Brunswick. The first area is Livingston, where building exteriors, terrain, pedestrian routes and outdoor fixtures are reviewed together at walking height. RuLive is a student project unaffiliated with Rutgers University.

## What's here

| Directory | Purpose |
| --- | --- |
| [campus-map](campus-map) | Three.js viewer, version selector, walking controls and loopback server |
| [modeling](modeling) | Building generation and validation scripts by revision |
| [master-round-8/tools](master-round-8/tools) | Survey processing, placement, assembly and outdoor checks |
| [modeling/round-8](modeling/round-8) | Current assignments, worktree setup, baseline hashes and release checks |

The public repository contains source and selected manifests. The campus model, survey tiles, aerial imagery, private field photos, scans, reference archives, local handoffs and generated previews stay outside Git. A fresh clone can build the viewer bundle. Rendering the campus and running evidence-dependent checks require the separate local archive. Some documentation links refer to that archive.

## Build the viewer bundle

From the repository root with Node.js and npm installed, run

```sh
npm ci --prefix master-round-5
node campus-map/tools/build.cjs
```

The viewer shares dependencies with the Round 5 renderer. Run the above in a fresh checkout. In the primary research workspace, preserve the pinned viewer while a review is active. With all [registered models](campus-map/releases.json) restored, run `node campus-map/server.cjs` and open [the local map](http://127.0.0.1:4177/).

## Contributing to the Livingston review

Read the [Round 8 plan](modeling/round-8/README.md) and [assignment registry](modeling/round-8/plan.json). The main checkout owns the evidence and integrated scene. Each specialist works in a separate Git worktree. The master can create the layout and generate the local launch board using Python 3.11 or later.

```sh
python3 modeling/round-8/workspace.py --create
python3 modeling/round-8/prompts.py
```

Open the generated `modeling/round-8/index.html` locally. Keep evidence packets local and review the staged file list before publishing source. Historical generators may overwrite their original output paths.

Survey and footprint references include USGS 3DEP, NJOGIS and Rutgers GIS. The reconstruction is provisional and should not be used as a survey or an accessibility guide.
