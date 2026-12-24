# RuLive

RuLive is an independent student project reconstructing the five Rutgers–New Brunswick campuses in 3D. The local preview brings Livingston, Busch, College Avenue, Cook and Douglass into one searchable map. It supports 3D exploration on phones and computers, with Walk available on desktop. RuLive is unaffiliated with Rutgers University.

## Source checkpoints

| Directory | Purpose |
| --- | --- |
| [Round 13.5 interface](master-round-13-5/modules) | Search, saved places, campus switching, Map, 3D, desktop Walk and offline dining and transit demonstrations |
| [Round 13.5 renderer](master-round-13-5/engine) | View-dependent asset loading, landmark detail, lighting, reflections and mobile framing |
| [Assembly](master-round-13-5/assemble.py) and [repairs](master-round-13-5/repairs.py) | Verify producer inputs, preserve terrain contacts and apply provisional facade treatments |
| [Viewer checks](master-round-13-5/qa) | Browser journeys, camera sweeps, model validation and performance tests |
| [Round 12.5](master-round-12-5) | Map partitioning, lightweight landmark preparation and dependency manifests |
| [Round 11.5](master-round-11-5) and [Busch Blender study](master-busch-blender) | Campus assembly, landmark authoring, materials, planting and baking |
| [Round 10.5](master-round-10-5) | Terrain sampling, tile seams, building generation and validation |
| [Livingston viewer](campus-map) and [modeling](modeling) | Earlier campus viewer and building generators |

The public repository contains selected source code and compact runtime lookups. The campus models, Blender scenes, terrain tiles, aerial imagery, field photos, scans, specialist work packets, generated previews and local access links stay outside Git. Rendering the campus and replaying the full browser suite require the separate local archive. Some historical tools depend on the original worktree layout.

## Build the current renderer

In a fresh checkout with Node.js and npm installed, run these commands from the repository root.

```sh
npm ci --prefix master-round-5
npm ci --prefix master-round-12-5/vendor --legacy-peer-deps
node master-round-13-5/engine/bundle.cjs
```

The build writes the renderer to `master-round-13-5/cache/view.js`. This step checks the renderer build without the private campus assets. The complete viewer server requires the local assembly receipt and matching assets. Keep an active review workspace intact by testing the public build in a separate checkout.

## Source review

Commit a coherent change after its checks pass. Keep implementation, tests and documentation together when they describe the same change. The repository uses a source allowlist. When adding a new round, inspect ignored paths with `git status --ignored --short <directory>` and explicitly allow the reviewed source files. Review the staged diff and filenames before committing. Keep generated assets, local access codes and evidence private.

## Historical Livingston review

Read the [Round 8 plan](modeling/round-8/README.md) and [assignment registry](modeling/round-8/plan.json). The main checkout owns the evidence and integrated scene. Each specialist works in a separate Git worktree. The master can create the layout and generate the local launch board using Python 3.11 or later.

```sh
python3 modeling/round-8/workspace.py --create
python3 modeling/round-8/prompts.py
```

Open the generated `modeling/round-8/index.html` locally. Keep evidence packets local and review the staged file list before publishing source. Historical generators may overwrite their original output paths.

Survey and footprint references include USGS 3DEP, NJOGIS and Rutgers GIS. The reconstruction is provisional and should not be used as a survey or an accessibility guide.
