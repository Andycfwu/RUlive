# Livingston · Round 8 coordination

[Copy the seven launch messages](index.html) · [Plain text](PROMPTS.md) · [Assignment registry](plan.json) · [Pinned inputs](baseline.json) · [Outdoor review](../../master-round-8/previews/index.html) · [Current scene](http://127.0.0.1:4177/?v=environment#A/13)

**Stage 0 is ready. No specialist has started.** The existing Round 8 outdoors edition is the baseline for this coordinated pass. Keep its GLB, tools, inventory and screenshots intact. Only the master changes assignments, releases or shared systems. This plan governs the pilot. Earlier round prompts describe prior work.

## Staffing and sequence

1. Open **G01 Ground and hardscape** at Extra High. One owner reconciles raw earth, designed grades, all visible paving and the structures that hold it up. Several systems previously reshaped the same ground in succession. One person owns the cross-section from wall to path while master owns the public sampler and final mesh.
2. Use **Q01 Independent QA and references** at High. Reuse the existing research coordinator if free and independent of the modeling work. Otherwise start one new QA chat. Form an expectation list from references before reading proposed corrections. Reserve a reverse view for the retest.
3. Open **S01 Landscape and site assets** at High. Canopies, lanterns, furniture and planting often look alike from above and occupy the same space. One person reconciles IDs, quantities and clearances.
4. Send **B1** to existing building chat 1 for Henry’s threshold constraints. Existing chats 2–4 can take B2–B4 when their interfaces are needed. All four stay assigned to their buildings. A contact note never requires rebuilding a facade. Pilot packet requirements below supersede the general modeling delivery list. High is appropriate for these checks.

G01, Q01, S01 and B1 may run together immediately. The assignments gather evidence and identify interfaces only. No new geometry, distribution, shared edits or release work is authorized by these prompts. Existing separate private building work can continue under its own brief. Do not run repeated whole-campus exports in parallel.

**Pilot area.** Start with Henry’s Diner and the stair at the end of the umbrella row, photo sequence 0991–0996. Inspect the flight, both landings, rail, planting strip, pots, table row and LIV-HD-LID. Keep the S06 diner threshold separate. Its modeled center is about 30 m from the flagged brick points. Photos 0991–0992 show the pavilion and rail. Use 0993 and 0996 for context and 0994 for the reverse view. G01 also triages the remaining zone 01 ground flags. Only three of its 16 flags lie on the stair-side brick. The roughly 0.41–0.49 m differences there are an investigation trigger. Do not move the ground or add a step to erase a residual.

## File and decision ownership

| Decision | Sole writer | Boundary |
|---|---|---|
| Published coordinates, origin, surface version, cuts, combined export, shared assets and budgets, map, collision and release | Master | Everyone else proposes scoped changes to an exact base. Master owns final performance and acceptance. |
| Earth, curb, accessible route, stairs, plazas, garden deck floor, retaining/seat walls, structural rails, drains and markings | Ground | Own the joint, substrate, bed rim and rail on an outdoor stair. Site provides grate dimensions. Never resize a building to fit. |
| Planting, site assets, ground-mounted signs and lamps, outdoor furniture, bins and hardware | Site | Own live material and mulch within the ground outline. Propose one kit variant and placement manifest per design. Reuse IDs. Ground owns the drain opening and load-bearing slab. |
| Foundations, actual sill, recess, canopy on facade, attached sign or fixture and building-fixed rail | Assigned building chat | Record outward normal, left/center/right E,N,H and support polygon. Ground owns the landing and adjacent grades. Master controls intentional overlap and site cuts. |
| Evidence gaps, correction routing and independent retest | QA | QA may observe any issue. Send a request to its owner. Never edit another packet or declare a correction accepted. |
| Building and research archives | Existing owners under master coordination | Source files are read-only for this pilot. Propose photo deltas locally. Master folds them into the existing field list once after deduplication. |

Use the ten source paths in [the pin](baseline.json) and the existing [building board](../README.md). The [Round 7 source list](../../master-round-7-combined/inputs.json) requires the Tillett tower-fit override. Source files establish lineage. Always check the combined host for actual current placement. The optional bridge remains a separate study with both walls closed. D is 4180, separate from Apartments B. Beck NE is the Business end. Keep F009 unresolved. Preserve five confirmed umbrella tables near Lucy Stone. No repeated patio portraits or occupied-space capture.

## Git worktrees and local evidence

The main checkout on `main` owns integration, the running viewer, the Python environment and the local evidence archive. The public repository contains source code. Camera files, models, scans, surveys, private notes, generated sheets and work packets stay on the original machine. Links into these resources are local to the main checkout. Use the full absolute paths on the [local launch board](index.html). Rebuild it from main with `python3 modeling/round-8/prompts.py` using Python 3.11 or later.

From the primary project folder, check the layout with `python3 modeling/round-8/workspace.py`. Master can add missing worktrees with `--create` after restoring the local archive. Never overwrite an existing checkout. The sibling directory is named after the main project with the suffix `-worktrees`.

| Ticket | Folder in that directory | Branch |
|---|---|---|
| G01 | `ground` | `codex/r8-ground` |
| Q01 | `qa` | `codex/r8-qa` |
| S01 | `site` | `codex/r8-site` |
| B1 | `building-1` | `codex/r8-building-1` |
| B2 | `building-2` | `codex/r8-building-2` |
| B3 | `building-3` | `codex/r8-building-3` |
| B4 | `building-4` | `codex/r8-building-4` |

Run each assignment inside its own checkout. Read evidence from the primary directory with absolute paths. The sampler and ticket tools locate that directory through Git. The pilot uses local, ignored packets only. Master reads all seven directories directly. No commit or push is needed for evidence. For later authorized code changes, review staged source and the local checks before committing to the assigned branch. Master reviews the diff against main and stages the combined result for QA. Never publish private evidence or include it in a PR. Integrate a new shared baseline between assignments, then bring each idle branch forward with a fast-forward when possible. Preserve divergent work for review.

Master checks from the primary checkout

~~~sh
P=phase-2/build/env/bin/python
D=modeling/round-8
"$P" -B "$D/board.py" check
"$P" -B "$D/ground.py" 155138.45470 187803.76975
~~~

- **Claim** with `board.py claim G01` using the correct ID. The command creates an exclusive directory in `modeling/round-8/work/` with an immutable ticket, status and findings header. It refuses existing claims. To resume a known session, verify its ticket and ownership first. Other chats leave it alone. Do not delete or overwrite an abandoned claim. Master issues a new ID.
- **Work** only inside that ticket. Start STATUS.md with Working, Blocked or Ready for review. At each meaningful checkpoint give the question, progress and next dependency. Record a blocker immediately and continue unaffected work. A chat cannot wake other chats through a file. Send the master a short checkpoint when a decision is needed. There is no background polling.
- **Findings** use the generated CSV header. IDs are unique within a ticket and prefixed by the ticket ID. The subject is an existing feature/control ID, root plus named contact, or exact coordinates. G01 must use the literal E,N pair as a single quoted field for all 16 rows. The owner is the person who would fix it, one of ground, site, qa, b1, b2, b3, b4, master. Use verified, inferred or unknown for the stated finding. Split a verified presence and an estimated measurement if necessary. Only the master assigns permanent IDs to new geometry.
- **Submit** with `board.py submit G01` after adding HANDOFF.md, checks, dependencies and precise photo deltas. Submission seals the packet with hashes. Leave it read-only afterwards. Cross-ticket disagreements on the same subject are expected. Master links them to a single action. A private result stays provisional until integrated and retested. The guard detects changes to pinned files and sealed packets. It cannot stop arbitrary writes or recover deleted files.
- **Priorities** are first access and physical conflicts, then recognizable missing features, then visible finish issues. For every uncertain item give campus, building, side, level, reference and the smallest missing fact. Capture requests include camera position, direction and priority after existing evidence has been exhausted. Keep local requests in the packet and refer to [Photos Needed](../../master-round-8/PHOTOS_NEEDED.md) and [the research list](../../research/livingston/PHOTOS_NEEDED.md). Ask Andy only for unresolved identifications or genuinely new field evidence.

Example finding, illustrating format only

~~~csv
id,subject,zone,owner,confidence,evidence,finding,next_check
G01-001,"155136.75,187797.25",01,ground,verified,master-round-8/assets/priority-ground.csv,Brick is 476 mm below the local 2023 median in this screen,Check both landings before inferring the cause
~~~

## Surface and evidence contract

- Follow [modeling standards](../../RULIVE_MODELING_STANDARDS.md) for metric transforms, materials, identity exports and building budgets. EPSG 6526 E and N, NAVD88 H. Blender XYZ equals E−155235, N−187849, H−35. glTF XYZ equals E−155235, H−35, 187849−N. Apply the axis change once. The cached points in master-round-8/build/cloud.npy use E−155000, N−187000 and absolute H. The 2025 map.jpg has top left E154945 N187975 at 0.15 m per pixel, north up. See [the survey reader](../../master-round-8/tools/survey8.py).
- [ground.py](ground.py) wraps [the existing sampler](../../master-round-8/tools/site8.py) with an explicit pinned GLB. Direct `site8.surface()` defaults to the older Apartments parent. Use `sample(E,N)` or the CLI. The default H is the highest eligible finished triangle. Use `--layer 'Commons / Plaza'` for an exact layer, inspect all hits for edges or stacked floors, and preserve null for missing coverage. A point test cannot establish full-foot contact, the underside of a bridge, or bare earth. Clip the full support polygon to relevant triangles when that matters.
- The four LAZ headers total 161,402,694 records. The [clipped survey](../../master-round-8/assets/flights.csv) retained 5,137,377 non-withheld points from 18 April 2023 UTC, including 3,330,274 class 2. Class 1 remains unclassified. The 2025 six-inch ortho and the [field packet](../../master-round-6/field-2026-12-17/index.html) describe different dates and seasons. Reuse [measurement rules](../../research/livingston/_shared/METHODS.md), [evidence assignments](../round-7/evidence.csv), [video notes](../../research/livingston/VIDEO_REVIEW.md) and [research standards](../../RESEARCH_STANDARDS.md). No reason to decode all four LAZ files for every ticket.
- Use [inventory.csv](../../master-round-8/assets/inventory.csv), [coverage.csv](../../master-round-8/assets/coverage.csv), [layers.csv](../../master-round-8/assets/layers.csv) and [the asset library](../../master-round-8/tools/kit.cjs) directly. The earlier row IDs are frozen identifiers within this snapshot. Explicitly map old to new when resequencing. Treat a heading, proximity, mesh name, or fitted surface as limited evidence. Grade-review uses reference minus model. In priority-ground, delta_mm uses model minus the 2 m neighborhood median. The difference_m field uses the grid minimum.

## Integration and exit tests

1. **Pilot decision.** Master reads the three sealed findings, the existing A controls and any B1 clarification. For every issue record fix, retain, evidence hold or reject and a reason on the next master assignment. A diagnosis can close with no mesh change. Keep separate outcomes for unsurveyed facts. Never undertake all 15 zones as a single edit.
2. **Geometry assignment, only after review.** Master issues the next bounded scope with the accepted host hash, changed IDs, exact replacement names or cut polygon, adjacent constraints, evidence and test views. Use a fresh private output per owner, never a second integrated-campus fork. Ground goes first on common surfaces. Incorporate accepted building constraints, preserve the seams and re-sample the finished export. Freeze its hash and layer names. Only then place affected fixtures and vegetation. Site kit research and building work outside shared interfaces may continue earlier. Any changed input hash requires a fresh affected-contact check.
3. **Staging.** Master integrates once into a new sibling release, keeps the old version selectable and registers the candidate below the default in [releases.json](../../campus-map/releases.json). Retain the bridge as a separate file. Replace exactly the listed roots or cut faces, including superseded finish and collision records. Reopen the GLB, validate embedded resources and identity roots, compare unaffected subtree fingerprints, require unique IDs, rerun seam, footprint, route and full support tests. Check the new surface list against the viewer. The old assembly, inventory and gallery scripts have fixed destinations or assumptions. Redirect inputs and outputs explicitly in master-owned staging. Do not rerun them on the frozen baseline.
4. **Render proof.** Master runs `node modeling/round-8/live.cjs environment` for baseline or replaces environment with the exact staged release ID. Keep the pinned viewer and bridge for this comparison. The registered directory needs assets/assembly.json with sha256. Each run writes a new runs/ folder. It verifies served digests, the browser's selected model requests, camera labels, 11 actual renders and Club motion and collision. The older map review targets `?v=current`, which means Round 7 Combined. A changed-pixel fraction is a review lead. Require independent QA to see each affected feature in the combined map in a matching pedestrian view and an overhead or reverse angle, test the nearest usable route and inspect unexpected differences. A private GLB, passing validator or unchanged distant capture alone cannot close a ticket.
5. **Acceptance.** QA returns a separate dated result per issue with release ID, SHA, view, expected versus actual and pass, fail or evidence hold. Master records the decision in the new version handoff, merges evidence changes, and only then promotes the version. Keep the prior version for rollback. New angles or revisions reopen a previously settled feature only for new evidence, a changed dependency, a reproducible defect or performance regression.

### Baseline and scorecard

[Browser replay](runs/environment-1797560157781/review.json) · [Ground issues](../../master-round-8/assets/priority-ground.csv) · [Inherited controls](../../master-round-8/assets/grade-review.csv) · [Technical audit](../../master-round-8/README.md)

| Measure | Reference | Rule |
|---|---|---|
| Zone coverage | 15 open. 71 of 225 category cells partially inventoried. 154 without item-level records | Record reviewed, evidenced absent, still unknown and accepted separately. A missing item record leaves presence unresolved. |
| Presence | 50 verified, 1,661 inferred, 15 area gaps | Track verified upgrades, location and dimension confidence and holds by stable subject. One table with an umbrella may span several records. |
| Terrain | 39 persistent ground differences from 73,208 checks, plus 78 earlier contact flags | Track dispositions and retests. Deliberate decks and foundations may explain differences. No blanket flattening. |
| Support | 401 selected samples, maximum recorded nearby vertex residual 9.19 mm | Recheck all unchanged contacts and affected footprints. Explain intentional embedment. No new floating objects, duplicate IDs, grade jumps or blocked doors. |
| Cost | 247,817,180 bytes, 2,515,453 GLB triangles, 180 median draw calls and 871,192 median submitted triangles | Review rises over 10% in either median on the identical software-rendered 11-view suite. Treat that as a review trigger, never a reason to erase measured detail. Require device testing before broader rollout. |

**Round exit.** Close the pilot when its contact and evidence decisions are recorded, changes or justified retentions have passed the combined checks and QA has verified the result. Then prioritize Carr, Tillett and Lucy Stone contacts, Beck and Business approaches, the Student Center and Dining, followed by the other residential, plaza, parking and perimeter gaps. Complete the Livingston round only after every zone and category has a documented review, all 39 and 78 flags have dispositions, every accepted change is in a single validated release, and no unresolved access or collision regression remains. Any deferred scope needs a named owner, evidence requirement and explicit master disposition. A release with holds is partial. Count a zone complete only when all its in-scope holds are resolved. No completion percentage based on asset counts.

**Scaling.** Carry the roles, handoff schema, datum discipline, asset library and tests to the next campus. First move bounds, origin, zone rules, cameras and source manifests into campus configuration. Split the large base into independently loadable tiles before a five-campus build. Add a separate discipline only after repeated independent backlogs or an actual performance bottleneck justify it. This pilot is Livingston-only.
