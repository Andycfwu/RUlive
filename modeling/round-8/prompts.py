"""Render the board's assignment names, scopes and launch text into the same copy format as Round 7."""
from board import HERE,TASKS,PLAN,baseline
from workspace import ROOT, tree, branch
from shlex import quote
from html import escape
from textwrap import dedent
b=baseline()
roles={
'G01':('1 · Terrain and hardscape','Extra High',"""
Work on the ground diagnosis only. Check master-round-8/assets/priority-ground.csv, ground-screen.csv, tiles.csv and flights.csv. Inspect master-round-7-plaza/tools/ground.py and props.py, master-round-7-apartments/tools/sitebuild.py and the inherited floor names. Use the existing cropped returns in master-round-8/build/cloud.npy if present, confirming units, classes, coverage and provenance from master-round-8/tools/survey8.py. Use raw LAZ only for missing evidence. Distinguish a return on a raised structure, deliberate grading, a stale control, smoothing and an actual discrepancy. A low class-2 return alone cannot set a finished grade.

For all 16 zone 01 candidates give one row each with the exact two CSV coordinates as one quoted E,N subject. Use delta_mm for model minus the 2 m neighborhood median. The difference_m column instead uses the minimum class 2 grid. Include absolute modeled H, mesh, local range and a decision with evidence. Trace the three Commons / Brick points at the stair in a section through the two landings and rail ends. Compare 0991–0992 at the rail to 0994 looking back and the prior transects in modeling/apartments-a/round-4/shade-site.csv. Check the existing step count at each end. Preserve the separate S06 shop grade. Identify adjacent faces, continuity constraints, affected objects and the smallest safe change or hold. No remeshing or grading.
"""),
'Q01':('2 · Independent QA and references','High',"""
Act as the independent reviewer. If you were the research coordinator, keep the existing queue and source packets read-only. Do not launch a swarm. Form a dated expectation list from field images 0991–0996, the 2025 aerial, modeling/round-7/evidence.csv, the Apartments A evidence and research/livingston/VIDEO_REVIEW.md before looking at other chats’ conclusions. Use 0993 and 0996 for context. Keep 0994 out of the initial interpretation for a reverse-angle check. Log what is obscured or changed since capture.

Review http://127.0.0.1:4177/?v=environment#A/13 and master-round-8/previews/henry-after.jpg and z01.jpg. If the server is stopped, use the saved views and state which live checks were unavailable. Compare the stair, rail, cover, wall, umbrella row, trees and pedestrian clearance. Give the viewpoint, reference, observed behavior, impact, owner, measurable retest and any uncertainty. Record a short repeatable walk with start, direction and expected stops. Include a confirmed control even if no defect is established. Deduplicate requests against master-round-8/PHOTOS_NEEDED.md. Do not fix or approve your own findings. A later assignment will retest an exact staged release.
"""),
'S01':('3 · Landscape and site assets','High',"""
Treat vegetation, movable seating and fixtures as one spatial inventory. Review master-round-8/assets/inventory.csv, layers.csv, scene.json, crowns.csv, master-round-8/tools/kit.cjs, master-round-7-plaza/tools/props.py and the relevant apartment records. Compare 0991–0996 to master-round-8/build/map.jpg and the 2023 vertical returns in master-round-8/build/cloud.npy. Check offsets and pixel size in master-round-8/tools/survey8.py. Account for seasonal shade changes. Check both sides of the stair and the diner row. Distinguish fixed trees, wells, lights, cover and shade posts from movable tables, chairs, planters and folded umbrellas. Separate verified presence from counts, station, size and orientation. A crown, an umbrella and a lamp head are not interchangeable evidence.

Carry existing IDs forward including LIV-HD-LID. Identify the actual exported host or batched component, potential duplicates, gaps, occlusions and likely offsets. For each proposed change give keep, move, replace, add, remove or hold, with supporting layer, footprint, evidence and affected neighbors. Propose a reusable variant only if it differs materially from the existing kit. Record bed boundaries and drain cuts as ground requests. Mark final H pending the approved finished surface. No kit, mesh, placement or inventory edits.
"""),
'B1':('Building chat 1 · Carr, Beck and A','High',"""
Continue as building chat 1. Preserve Carr and Beck. Limit the new note to Apartments A at Henry’s. Inspect 0991–0996, the A handoff and S06 in modeling/apartments-a/round-4/approaches.csv and bays.csv. Use shade-site.csv as prior sections. Check the distance to the detached pavilion before relating the sill to the stair. Record the fixed sill endpoints, wall face, outward direction, nearby canopy or support and any offset that constrains the freestanding stair. The adjacent umbrella row, trees, low walls, pavement and rail are shared site work. Do not take ownership of them.
"""),
'B2':('Building chat 2 · Lucy Stone, Business and B','High',"""
Continue as building chat 2. Preserve Business School and B. Use modeling/lucy-stone-hall/round-2/contacts.csv, the handoff, 1039–1045 and master-round-8/assets/grade-review.csv. Classify the 42 Lucy Stone jamb and sill controls in groups by opening. Indicate which actually constrain access, which are provisional or fixed glazing and which lack a positive identification. Cite each control ID in the note. Do not align the building to the turf.
"""),
'B3':('Building chat 3 · Tillett and C','High',"""
Continue as building chat 3. Preserve Apartments C. Use only modeling/tillett-hall/round-4/tower-fit/ as the Tillett source. Review its combined-feet.csv, foot-points.csv, new-contacts.csv, photos 1028–1035 and master-round-8/assets/grade-review.csv. Separate the 31 post records and three foot controls by host and footprint, including the Lucy side. Check full contact extents where possible. Distinguish modeled embedment from a wall, post or walking surface issue. Keep N3 provisional. No support or grade changes.
"""),
'B4':('Building chat 4 · Student Center, Dining and bridge','High',"""
Continue as building chat 4. Inspect the Student Center and Dining handoffs, the patio photos 0952–0953 and 0956–0958, and crossing evidence 0959–0960 and 0967–0970. Identify host-side sill endpoints, outward directions, closed wall interfaces and the limits of the two grade checks on the patio. LSC 4 is the Joyce Kilmer return. Preserve both hosts, the detachable bridge and existing apron controls. Measured clearance remains unresolved. Do not request interior capture.
""")}
def render(k,extra):
    job=TASKS[k]
    owner=job['owner']
    checkout=tree(owner)
    ref=branch(owner)
    py=quote(str(ROOT/'phase-2/build/env/bin/python'))
    enter='cd '+quote(str(checkout))+' && test "$(git branch --show-current)" = '+quote(ref)
    buildings=PLAN['owners'][job['owner']]
    files=''
    if isinstance(buildings,list):
        files='\nYour retained source files are '+', '.join(b['building_sources'][r] for r in buildings)+'. Building work stays in the existing assignment. Continue separately authorized private revisions in their own new directories. This task only adds a coordination note.\n'
    return f"""Your Livingston Round 8 assignment is {k} ({owner}). Use only the existing worktree {checkout} on branch {ref}. Begin by running
{enter} && git status --short --branch
If the directory or branch check fails, stop and report the mismatch. Never switch, reset, rebase, pull, or create another branch. Use this worktree as your working directory for every command and file edit even if the chat opens in the main project.

{job['scope']} This is evidence and interface work only. Do not start a full reconstruction, edit shared files or run old build scripts.

Read modeling/round-8/README.md, modeling/round-8/plan.json and RULIVE_MODELING_STANDARDS.md in your checkout. The primary checkout is {ROOT} on main. All evidence, building sources, research, assets, previews, earlier releases and master-round-8/README.md in this brief are paths relative to that primary directory. Read those files in place, without writing to main. Use the pinned environment release, master-round-8/assets/Livingston.glb at identity, with the bridge separate. The pilot supersedes historical instructions and the general modeling delivery list.

Claim your ticket once
{enter} && {py} -B modeling/round-8/board.py claim {k}
If the claim fails, do not take over another session. Report the reason to master. On success, write only in {checkout}/modeling/round-8/work/{k}/ and keep STATUS.md current. The field photos are in {ROOT}/master-round-6/field-2026-12-17/thumbs/IMG_NNNN.jpg. From your worktree query released surfaces with {py} -B modeling/round-8/ground.py E N using actual EPSG 6526 coordinates in metres. Heights are NAVD88 metres.
{files}
{dedent(extra).strip()}

Fill the generated findings.csv with stable IDs such as {k}-001, one subject per finding, the two-digit zone, fix owner, confidence, traceable evidence, finding and next check. Record exact coordinates or mapped feature IDs, source dates, and remaining doubts in HANDOFF.md. Include checks actually run, blockers, downstream dependencies and the smallest justified next action. For unresolved views, record a precise exterior photo request with priority, location, side, level, vantage and direction. Use existing evidence first. Never mark your work accepted. Run
{enter} && {py} -B modeling/round-8/board.py submit {k}
Then freeze this packet, report its path and main result, and stop. Do not publish, commit, spawn other agents or modify any release."""
page=[]
plain=['# Round 8 · Launch messages','', 'Use G01, Q01 and S01 once each. Use B1–B4 only for the specific existing chats. [Rules and handoff format](README.md) · [Copy buttons](index.html)','']
for i,(k,(title,level,extra)) in enumerate(roles.items()):
    msg=render(k,extra)
    plain.extend(['## '+title+' · '+level,'','~~~text',msg,'~~~',''])
    page.append(f'<article id="{k}"><header><div><small>{k} &nbsp; / &nbsp; {level}</small><h2>{escape(title)}</h2></div><button data-k="{k}">Copy prompt</button></header><code>{branch(TASKS[k]["owner"])}</code><p>{escape(str(tree(TASKS[k]["owner"])))}</p><p>{escape(TASKS[k]["scope"])}</p><details><summary>Read full prompt</summary><pre>{escape(msg)}</pre></details></article>')
(HERE/'PROMPTS.md').write_text('\n'.join(plain))
(HERE/'index.html').write_text("""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Livingston · Round 8 launch</title>
<style>*{box-sizing:border-box}body{font:16px/1.5 system-ui;background:#f6f5ef;color:#253434;max-width:930px;padding:24px;margin:auto}main{border-top:3px solid #aa1232;padding-top:24px}h1,h2{margin:4px 0 12px;line-height:1.12;font:normal 30px Georgia}h1{font-size:46px;letter-spacing:-1px}small{color:#9c1332;text-transform:uppercase;letter-spacing:.1em;font-weight:650}article{background:white;border:1px solid #d4d9d4;padding:19px 24px;margin:12px 0;border-radius:10px}p{margin:6px 0 14px;overflow-wrap:anywhere}code{color:#16554d;font-weight:bold}button{color:white;background:#16554d;border:0;font:600 14px system-ui;border-radius:6px;cursor:pointer;padding:12px 18px}summary,a{color:#901736;cursor:pointer}pre{font:15px/1.55 system-ui;white-space:pre-wrap;overflow-wrap:anywhere}header{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap}nav{margin:14px 0 26px}</style>
<main><small>Scarlet Atlas &nbsp; / &nbsp; Livingston &nbsp; / &nbsp; Round 8</small><h1>Launch the Henry’s Diner pilot</h1><p>Start G01 and S01 in new chats. Use the research coordinator for Q01 if independent, otherwise open a third chat. Use the individual folders below. Each prompt checks its assigned branch. Copy each prompt once. This pilot collects evidence only.</p><nav><a href="README.md">Operating plan</a> · <a href="../../master-round-8/previews/index.html">Baseline review</a> · <a href="http://127.0.0.1:4177/?v=environment#A/13">See the approach ↗</a></nav>"""+''.join(page[:3])+"""<h2>Existing building chats</h2><p>Use these short assignments for contact questions. B1 helps the pilot. B2 through B4 can wait until their areas enter review.</p>"""+''.join(page[3:])+"""</main>
<script>for(const b of document.querySelectorAll('button'))b.onclick=async()=>{const a=b.closest('article'),p=a.querySelector('pre');try{await navigator.clipboard.writeText(p.textContent);b.textContent='Copied '+b.dataset.k}catch{a.querySelector('details').open=true;const r=document.createRange();r.selectNodeContents(p);const s=window.getSelection();s.removeAllRanges();s.addRange(r);b.textContent='Press ⌘C'}setTimeout(()=>b.textContent='Copy prompt',3200)}</script></html>""")
