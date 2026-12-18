# RuLive parallel modeling standards

**Round 8 takes precedence for current assignments.** Use your dedicated Git worktree and its assigned branch from the launch board. Read the evidence archive in the primary checkout. All same-folder instructions below describe earlier rounds. Follow the [operating plan](modeling/round-8/README.md) and [assigned prompt](modeling/round-8/index.html). Use the [pinned environment version](modeling/round-8/baseline.json) and check the released floor with [ground.py](modeling/round-8/ground.py). Keep each B1–B4 interface note inside its assigned ticket. Put separately assigned architectural revisions in fresh private building directories. Preserve existing anchors and report full sill and support extents. Only the master can change shared surfaces, registries, collision, the map or an existing release.

For each building review [YouTube walkthroughs](RESEARCH_STANDARDS.md#youtube-walkthroughs) and the [building video notes](research/livingston/VIDEO_REVIEW.md). Cross-check timestamps against your facade and field requests. Send remaining doubts with camera directions to the research coordinator.

This conversation that commissioned the four assignments is the master. Its durable record is [the assignment board](modeling/README.md). Each modeling chat owns one directory. Chats share files, so record decisions and results there even if the chat already explains them.

## Workflow

1. Read your PROMPT.md, the geographic notes in phase-1a/README.md and the current phase-3a/README.md. Treat earlier phase plans as history. Work locally in the assigned checkout. Keep all existing phases read-only.
2. Create STATUS.md in your folder with your scope, current step and evidence gaps. Update it at blockout, detail and handoff. If another session is active on the same folder, avoid concurrent writes.
3. Establish identity, footprint, roof levels, entry locations and street orientation before detailing. Compare an overhead overlay and a pedestrian view against evidence. Correct mismatches before investing in finishes. Continue through delivery without waiting for routine approvals.
4. Deliver a building-only asset and editable source. Master alone integrates, removes superseded geometry, alters shared materials or viewer code, runs combined tests and packages releases. No commits, pushes or publishing in this round.

## Placement contract

- One Blender unit equals one metre. X east, Y north, Z up. For projected EPSG:6526 easting E and northing N and NAVD88 height H in metres, Blender XYZ = (E − 155235, N − 187849, H − 35). Native glTF Y-up coordinates are (X, Z, −Y). Use the exporter axis conversion once. In the master viewer the asset loads at identity, with no recentering, scaling or manual rotation.
- Phase 3A street coordinates are rotated. Follow phase-3a/tools/terrain.py local() and dump() or studio.py pos(). Street (0, 0, 35) maps to Blender (65, −4, 0) and glTF (65, 0, 4). Do not transform a mesh twice.
- Apartment footprints come from phase-1a/results/plaza.gpkg layer Rutgers_footprints. Use phase-1a/results/roof_sections.csv for absolute roof elevations. Preserve stepped masses, ground slopes, passage clearances and existing grade transitions. Distinguish roof planes from parapets.
- For new buildings check CRS, raster bounds and nodata before sampling. Never treat missing heights as zero. If grade or roof evidence is incomplete, make provisional levels adjustable, document the uncertainty and mark placement provisional.
- Verify at least two widely separated footprint corners against the source after export. Record source and exported coordinates, horizontal offsets and roof checks. Aim for under 0.10 m conversion error at unchanged anchors. This tests the transform, not survey accuracy. Explain intentional setbacks separately.

## Visual and evidence standards

Use Phase 3A Building B as the detail benchmark. Review renders/Corner.png, Brick.png, Entry.png and Plaza.png under phase-3a. Match the real building’s silhouette, facade rhythm, recesses and material transitions at both walking and plaza distances. Preserve individual differences between buildings.

Use Rutgers GIS and project measurements first, then credible dated photos from multiple angles. Record source, URL or local path, date if known, view, supported feature, confidence and reuse conditions in sources.csv. Separate measurements, photo estimates and assumptions. Use original procedural or appropriately licensed assets. Keep reference-only photos out of shipped textures. Avoid invented signs, interiors or hidden details.

Use real geometry for silhouette, openings, frames and major relief. Use repeatable PBR maps for fine joints and grain. Keep color maps sRGB and data maps linear. Avoid baked sunlight, mirrored lettering, opaque black glass and overlapping transparent layers. Reuse materials and instances. Keep shared paths, planting, terrain, people, cameras and lights out of the building export.

## Delivery and checks

Within your folder supply the following files.

- STATUS.md with state, known limitations, checks actually run and next action. Use Ready for review, Provisional or Blocked at handoff.
- sources.csv and editable source under src/ with reproducible build instructions in HANDOFF.md. Include any required local textures and dependency versions.
- model.glb with embedded resources and one parent named for your assignment prefix. Prefix new object and material names with that prefix plus an underscore. Document any retained Phase 3A names needed for viewer compatibility.
- previews/ with an overhead footprint comparison, street view, entrance close-up and reverse view. Use matched before/after views for revisions. Label offline renders and actual browser captures separately.
- HANDOFF.md with coordinates, evidence gaps, exact old objects or groups to replace or retain, integration dependencies, file size, triangle count, material count, texture sizes and test results. Identify any local-only shader effects.

Reopen the exported GLB in a fresh viewer. Check scale, orientation, roof steps, normals, seams, floating elements, blocked entrances, depth flicker and missing resources. Initial review targets per building are 100,000 triangles, 10 MiB GLB and 2048 px maximum texture edge. These are trial budgets. Explain overages and preserve measured detail. Report untested checks honestly. A missing dependency should not stop independent research or source work.

## Safe builds

Phase 3A scripts write relative to their own files. Running them from a different working directory still rewrites shared outputs. Copy needed scripts into your own folder and explicitly redirect input paths to read-only data and every output to your folder. Keep virtual environments and caches private. The documented phase-3a/build/env/bin/python was absent at setup. Check available tools before choosing a build path. Never run shared save, archive or package commands from a modeling chat.
