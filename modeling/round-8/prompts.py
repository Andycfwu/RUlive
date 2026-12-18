"""Render the board's assignment names, scopes and launch text into the same copy format as Round 7."""
from board import HERE,TASKS,PLAN,baseline
from workspace import ROOT, tree, branch
from shlex import quote
from html import escape
from textwrap import dedent
b=baseline()
roles={
'G02':('1 · Ground and hardscape','Extra High',"""
Read G01 audit.csv, sections.csv, ties.csv and neighbors.csv, Q01 section.csv and eye.csv, S01 comparison.png and measurements.txt and B1 offsets.csv. Inspect 0991–0996, especially the pale band in 0994, and master-round-7-plaza/tools/ground.py and props.py. Preserve the two historical U,V blend limits as references only. Use the April 2023 cloud and 2025 aerial through master-round-8/tools/survey8.py. Distinguish observed edges, shadows, modeled surfaces and inferred joins.

Author a small reversible surface study. Start at LIV-HD-LID E155138.45470 N187803.76975 and bound the study by the nearest defensible joints between the lower landing and the first two tree wells. Derive both pale edges independently from fixed controls. Trace the route onward as context. Fit to the evidence without using seasonal shade centers as ground control. Keep the lid fixed. Compare existing and proposed brick, concrete, lawn and soil in identical top and 0994-like views. Show full lid coverage, all 24 rim samples, boundary height jumps, slope, walk width, support conflicts and both ends of the strip. Show any chair overlap with the frozen placements explicitly. Do not move furniture to make a pass.

Supply sections.csv with absolute E,N, existing and proposed H, layer, uncertainty and controlling evidence. Include separate profiles toward the flight and along the lid walk, and the rail-side taper. In edges.geojson record study limits, tie points and affected faces in local projected EPSG:6526 metres with that convention documented. Provide generator source and study.png. If underdetermined, show bounded alternatives as a non-integrable study and identify the deciding measurement. No wholesale offset, fabricated extra riser, cut to the release, change to S06, rail adjustment, or work on the rear swale.
"""),
'S02':('2 · Landscape and site assets','High',"""
Use S01 findings 015–060, measurements.txt and comparison.png, Q01-011–014, G01 ties.csv and B1 offsets.csv. Compare 0991, 0994 and 0995 against the four 2025 shade silhouettes. Read master-round-7-plaza/tools/props.py and master-round-8/tools/kit.cjs. The four folded red umbrellas are a December control. Their stations remain unknown. Preserve the rejected hidden tree and the existing light IDs.

Build an isolated reusable café setting in local metres, including a white pedestal table, white folding slat chair, folded red umbrella and pale planter. Capture the recognizable profiles and material differences. Reuse current forms where they already match. Evaluate the white arm bench and ribbed receptacle as separate candidates only where evidence is sufficient. Do not instantiate a guessed campus layout. No global shifts, new lamps or trees. No need to wait for G02.

Provide generator source, study.png with matched existing versus proposed eye-level and plan views, variants.csv with prior mesh/ID ranges, dimensions, source, confidence and triangle, material and draw costs. In footprints.csv give per-variant pivot, orientation convention, ordered base and maximum occupied envelope vertices in local metres, including chair projection and open space at the planter. Map each original element to retain, replace or hold so a future assembly cannot double them. Compare reuse cost for four settings. Deliver to master for later placement against a frozen finished surface. No edits to the shared kit.
"""),
'Q02':('3 · Independent walk QA','Extra High',"""
Work independently from the Q01 baseline, 0991–0996 and the viewer. Do not inspect unsubmitted studies. Read Q01 route.json, live.json, eye.csv, section.csv and the observer source. Do not run a sealed observer in place. Review campus-map/app.js floorAt and walk movement, campus-map/outdoors.js prepare and hit, plus master-round-8/tools/site8.py. Target http://127.0.0.1:4177/?v=environment#A/13. If unavailable, report it and continue offline. Never rebuild the viewer or restart another chat’s service.

Write replay.cjs in your ticket. Take the release ID as input, verify selected SHA and camera, save only to a fresh output folder and document viewport, headings and repeatability. Reproduce the 5.92 m straight stop and the 17.83 m offset control, checking whether both endpoints are joined entirely by paving. Identify the first obstructing triangle, mesh, and physical object where possible using a local instrumented copy or offline collision replay. Distinguish a real chair stop from an invalid blocker. Preserve an intentional stop as a positive test. Trace an alternative paved lane at the lid and both rail sides up and down, reporting any lawn detour or dead end. No collision relaxation.

Supply walk.csv with E,N,H, heading, floor, distance and first blocker per leg and treads.csv comparing visible tops, ground.py hits and browser eye minus 1.68 m at matched XY. Explain the 82–83 mm center differences and larger edge cases. Propose a bounded way to separate the visual surface from the walking proxy, excluding roof and wall hits. Give a reusable pass/fail test for the eventual combined release. This assignment establishes a baseline and cannot approve any future patch.
"""),
'B1-02':('Building 1 · Carr Library','High',"""
Leave Henry’s S06 and Beck unchanged. Resolve the last two inherited controls in master-round-8/assets/grade-review.csv, Carr arcade arcade_4 and Furniture carr pole light. Inspect modeling/carr-library/round-2/{HANDOFF.md,registration.csv,entry-grid.csv,approaches.csv}, master-round-7-carr/README.md and its assets/placements.csv and paths.csv, 1023–1027 and originals/Carr entrance.glb in the field packet. The scan constrains the upper arcade only. Use the recorded transform and check residuals.

Determine whether the −166 mm coping hit samples the intended floor and whether the +91 mm former pole has been replaced, relocated or actually lacks support. Trace each old point to its final named triangles, active feature and full support. Include all stacked hits and adjacent walk levels. Also assess the four zone 12 priority-ground points. Locate each relative to real arcade limits and paths before attributing it to Carr. No extrapolation to the southwest bank. Deliver contacts.csv with old versus current IDs, E,N,H, layer, footprint extrema, evidence and disposition for both legacy controls. Include flags.csv and a marked plan. Route pavement questions to Ground. Leave all geometry intact.
"""),
'B2-02':('Building 2 · Business School and Beck','Extra High',"""
Keep Lucy Stone glazing controls, three landing strips and Apartments B untouched. Focus on the Business School span and the two approaches toward Beck. Read modeling/business-school/round-3/{HANDOFF.md,axes.csv,asphalt.csv,road-edges.csv,supports.csv}, master-round-7-business/README.md and its assets/routes.csv and entrances.csv, and master-round-7-beck/assets/controls.csv. Use 0983–0990 plus 0976–0982 as Beck context. The Beck NE scan belongs to Beck alone and cannot locate Business supports.

On the released GLB calculate signed plan clearances from actual S08/S09 collars and bases to asphalt, any modeled curb and pedestrian strip. Compare to the earlier 0.482 and 0.155 m asphalt margins, explaining the exact edge and projection. Check the remaining eight axes as controls. Distinguish modeled roadway and vertical clearances from measured ones. Follow the two route branches through the grade split toward Beck. Classify the three zone 06 and two zone 07 flags by actual relationship to those paths, including remote or unrelated points. Preserve both approaches, all ten axes, F009 uncertainty and the road hold. Deliver clearances.csv with nearest pairs of E,N,H, edge, margin and confidence, flags.csv and a plan/section. No road, curb, post or entrance edits.
"""),
'B3-02':('Building 3 · Apartments C','High',"""
Keep Tillett infill, W09, the W11–13 seam and both flights unchanged. Focus on Apartments C at 95 Joyce Kilmer, the garden passage toward B and the opposite courtyard and parking doors. Read modeling/apartments-c/round-4/{HANDOFF.md,contact.csv,cross-slope.csv,host-edges.csv}, master-round-7-apartments/README.md, assets/routes.csv, assets/placements.csv there and the C covers in master-round-8/assets/inventory.csv. Inspect 1013–1020. Treat 1014 and 1015 as opposite entrances.

Trace both covered routes from outside joint to outside joint along center and edges, including paved exit corners, the two square covers and the garden connection. Distinguish the historical 113–189 and 41–48 mm passage drops from remaining differences on the released surface. Check actual sill and rail footprint clipping, including the reported underside overlaps up to 17.4 and 3.7 mm. Separate intended seat embedment from exposed steps, slope discontinuities and obstructions. Do not infer an accessible route from a center trace. Deliver passages.csv with E,N,H, route, station, layer, edge delta and field limits, rails.csv with full contact ranges and disposition, and paired sections. Use zone 03 only for a true B-side tie. No ground or rail edits.
"""),
'B4-02':('Building 4 · Dining and Rutgers Club','High',"""
Keep both bridge hosts closed, the bridge removable and the Student Center patio unchanged. No repeat clearance study. Inspect modeling/dining-commons/round-4/{HANDOFF.md,stations.csv,exported-sills.csv,club-group.csv,master-check.csv}, master-round-8/assets/inventory.csv, contacts.csv and layers.csv, and the current Club views DIN/7 and DIN/8. Review 1021–1022 for Avenue Eats, 0967–0970 for arcade context and 0971–0973 for Club. Use 1023–1027 for Carr-side context only. No interior capture.

Test the Avenue Eats and Carr-facing pairs across both ends and full landing polygons. Re-evaluate the earlier +31 and −11 mm reports against the correct outward finish. Keep the Club right-hand door group distinct from fixed left glazing and the full bank center. Identify each surviving tree or planter implicated in the historic Club conflict, including replacements, and check current entry widths, low branches, bench route and support footprints. Distinguish canopy projection from a walk-height obstruction. Retain main Dining as a control. Provide doors.csv with normals, absolute endpoints, layer, signed extrema and evidence, obstacles.csv with feature IDs, nearest clearances and disposition, and one section and annotated plan. No tree movement, paving or door changes.
""")}

def render(k,extra):
    job=TASKS[k]
    owner=job['owner']
    checkout=tree(owner)
    ref=branch(owner)
    py=quote(str(ROOT/'phase-2/build/env/bin/python'))
    enter='cd '+quote(str(checkout))+' && test "$(git branch --show-current)" = '+quote(ref)
    primary=ROOT/'modeling/round-8'
    previous=job['prior']
    allowed=('You may include one isolated study.glb up to 8 MiB with source, validation and a scale check. No copies of the campus or building exports.' if 'study' in job else 'Analysis only. No GLB exports or geometry edits.')
    sources=('Read the relevant sealed files in '+', '.join(str(tree(TASKS[x]['owner'])/'modeling/round-8/work'/x) for x in ['G01','S01','Q01','B1'])+'.' if owner in ('ground','site') else 'Previous packet in this checkout is modeling/round-8/work/'+previous+'/.')
    flags=(' In flags.csv use one row per priority-ground.csv point for your assigned zones. Preserve the exact E and N strings as separate columns. Include model_H, mesh, delta_mm (model minus 2 m neighborhood median), evidence, interpretation and next action.' if 'flags.csv' in job['required'] else '')
    return f"""RuLive · Livingston Round 8, second assignments. You own {k} on {ref}. Your prior ticket {previous} is sealed. Begin in the existing worktree
{enter} && git status --short --branch
Use this path for every command and edit. If the check fails or a claim is already taken, stop and report it. Never switch branches, reset, pull or edit the primary checkout.

{job['scope']} {allowed}
Read {primary}/review-1/README.md, modeling/round-8/README.md and modeling/round-8/plan.json, and RULIVE_MODELING_STANDARDS.md. Skip old pilot launch instructions. {sources}
Claim once
{enter} && {py} -B modeling/round-8/board.py claim {k}

Write only inside {checkout}/modeling/round-8/work/{k}/. Keep STATUS.md current. All references to models, photos, source data and historical releases resolve under {ROOT} read-only. Use master-round-8/assets/Livingston.glb at identity, release environment SHA-256 {b['sha256']}, bridge separate. Photos are master-round-6/field-2026-12-17/thumbs/IMG_NNNN.jpg. Use EPSG:6526 E,N and NAVD88 H in metres. Query the highest eligible finish and inspect all layers at overlapping faces via {py} -B modeling/round-8/ground.py E N from your assigned worktree.

{dedent(extra).strip()}

Required files include {', '.join(job['required'])}.{flags} Fill findings.csv with its exact header, IDs {k}-001 onward, two-digit zone in {job['zone']}, owner from plan.json, verified/inferred/unknown confidence, mapped subject, evidence and next check. Give changed or held IDs, checks actually run, uncertainties, dependencies and minimal next action in HANDOFF.md. Record missing facts without fabricating measurements. Deduplicate any exterior capture request against modeling/round-8/review-1/PHOTOS_NEEDED.md with priority, position, direction and feature. Handle independent evidence even if another source is missing. Do not run old generators in place or write to earlier packets. No publishing, committing, spawning agents or shared edits.
Submit from your worktree
{enter} && {py} -B modeling/round-8/board.py submit {k}
Only after success freeze the packet, report its full path and main result to master and stop. No self-approval or integration."""
page=[]
plain=['# Round 8 · Wave 2 prompts','', 'Send one prompt to each existing chat. Begin with G02, S02 and Q02. All seven can run together. [Rules and handoff format](README.md) · [Copy buttons](index.html)','']
for i,(k,(title,level,extra)) in enumerate(roles.items()):
    msg=render(k,extra)
    plain.extend(['## '+title+' · '+level,'','~~~text',msg,'~~~',''])
    page.append(f'<article id="{k}"><header><div><small>{k} &nbsp; / &nbsp; {level}</small><h2>{escape(title)}</h2></div><button data-k="{k}">Copy prompt</button></header><code>{branch(TASKS[k]["owner"])}</code><p>{escape(str(tree(TASKS[k]["owner"])))}</p><p>{escape(TASKS[k]["scope"])}</p><details><summary>Read full prompt</summary><pre>{escape(msg)}</pre></details></article>')
(HERE/'PROMPTS.md').write_text('\n'.join(plain))
(HERE/'index.html').write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Livingston · Round 8 launch</title>
<style>*{box-sizing:border-box}body{font:16px/1.5 system-ui;background:#f6f5ef;color:#253434;max-width:930px;padding:24px;margin:auto}main{border-top:3px solid #aa1232;padding-top:24px}h1,h2{margin:4px 0 12px;line-height:1.12;font:normal 30px Georgia}h1{font-size:46px;letter-spacing:-1px}small{color:#9c1332;text-transform:uppercase;letter-spacing:.1em;font-weight:650}article{background:white;border:1px solid #d4d9d4;padding:19px 24px;margin:12px 0;border-radius:10px}p{margin:6px 0 14px;overflow-wrap:anywhere}code{color:#16554d;font-weight:bold}button{color:white;background:#16554d;border:0;font:600 14px system-ui;border-radius:6px;cursor:pointer;padding:12px 18px}summary,a{color:#901736;cursor:pointer}pre{font:15px/1.55 system-ui;white-space:pre-wrap;overflow-wrap:anywhere}header{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}nav{margin:14px 0 26px}</style>
<main><small>Scarlet Atlas &nbsp; / &nbsp; Livingston &nbsp; / &nbsp; Round 8</small><h1>Round 8 · Wave 2</h1><p>Send one prompt per existing chat. Ground, Site and QA can start together at Henry’s. The four building checks can run alongside them. The first seven handoffs stay sealed.</p><nav><a href="review-1/README.md">Master review</a> · <a href="review-1/PHOTOS_NEEDED.md">Field checks</a> · <a href="http://127.0.0.1:4177/?v=environment#A/13">Henry’s in the map ↗</a></nav>"""+''.join(page[:3])+"""<h2>Building checks</h2><p>Use the existing building chats. Each prompt checks its own worktree and branch.</p>"""+''.join(page[3:])+"""</main>
<script>for(const b of document.querySelectorAll('button'))b.onclick=async()=>{const a=b.closest('article'),p=a.querySelector('pre');try{await navigator.clipboard.writeText(p.textContent);b.textContent='Copied '+b.dataset.k}catch{a.querySelector('details').open=true;const r=document.createRange();r.selectNodeContents(p);const s=window.getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Press ⌘C'}setTimeout(()=>b.textContent='Copy prompt',3200)}</script></html>""")
