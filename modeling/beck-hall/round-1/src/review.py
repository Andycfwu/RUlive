"""Local review board. Index only generated browser captures."""

from data import *
from PIL import Image

out = ROOT / "previews"
views = {
    "Entry": "01   Upper entrance from the fork",
    "Approach": "02   Capped wall and NE return",
    "Address": "03   Address plate trial",
    "High": "04   Glazed bank and threshold",
    "Wall": "05   Along the capped wall",
    "Fork": "06   Business School walk",
    "Slots": "07   Eight apparent NE stacks",
    "Bank": "08   Recess and head details",
    "FullNotch": "09   SE end from Dining",
    "Notch": "10   Notch trial at v8–10",
    "Sill": "11   Lower sill and jambs",
    "Lower": "12   Lot-side descent and base",
    "Base": "13   Exposed field-side base",
    "Field": "14   Three tiers on F014",
    "Hedge": "15   Behind the hedge line",
    "FieldEnd": "16   Roof screen and panels",
    "Step": "17   Stepped field end",
    "End": "18   Northwest name trial",
    "Aerial": "19   Stepped roofs",
}
assert set(views) == set(json.loads((out / "cameras.json").read_text()))
md = """# 4145 · Matched exterior review

[Interactive comparison](Compare.html) · [North-up overlay](Overlay.png) · [Sections](Sections.png) · [Handoff](../HANDOFF.md)

Chromium software WebGL, 1200 × 750. Each pair uses the same camera, illustrative study ground and local daylight. The first column shows the initial massing geometry rendered again on the corrected study surface. The second shows the building candidate. Exposed edges and clipped background at distant survey gaps belong to the local study. The preview deliberately omits vegetation to reveal the base. Unverified faces are closed with removable brick infill. The low door is a test. The two diagrams are offline survey plots.

| Camera | Massing | Candidate |
| --- | --- | --- |
"""
opts = ""
for key, title in views.items():
    for prefix in ["", "Block-"]:
        with Image.open(out / (prefix + key + ".png")) as im:
            assert im.size == (1200, 750)
            im.verify()
    md += f"| {title} | [Block](Block-{key}.png) | [Detail]({key}.png) |\n"
    opts += f'<option value="{key}">{title}</option>\n'
(out / "README.md").write_text(md)
(out / "Compare.html").write_text(
    """<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width, initial-scale=1">
<title>Beck Hall · 4145</title><style>
body{font:16px system-ui;color:#203947;background:#faf8f2;margin:auto;padding:2vw;width:min(94vw,1120px)}
header,footer,nav{display:flex;gap:1em;flex-wrap:wrap;align-items:center;justify-content:space-between}
small,a{color:#913e32}small{font-weight:700;letter-spacing:.09em}h1{margin:.15em 0;font-size:clamp(22px,3vw,34px)}
select{padding:10px;font:inherit;max-width:100%;background:white;color:inherit;border:1px solid #b6bdc1}
figure{position:relative;aspect-ratio:1.6;margin:1em 0;overflow:hidden}
img{position:absolute;width:100%;height:100%;inset:0}
#base{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
i{position:absolute;left:var(--cut);height:100%;border-left:2px solid white}
input{flex:1;min-width:60px;accent-color:#983a2f}
nav{justify-content:start;border-top:1px solid #ddd6cd;padding:1em 0}
</style>
<header><div><small>LIVINGSTON &nbsp; / &nbsp; 4145 &nbsp; / &nbsp; ROUND 1</small><h1>Beck Hall</h1></div>
<select aria-label="View">"""
    + opts
    + """</select></header>
<figure style="--cut:18%"><img id=detail alt="Exterior study"><img id=base alt="Blockout"><i></i></figure>
<footer>Blockout<input type=range aria-label="Blockout visible" value=18>Candidate</footer>
<p>Provisional exterior and illustrative terrain. The SE entrance, both sills and lettering positions need field confirmation. Brick infill covers undocumented openings.</p>
<nav><a href="Sections.png">Landing sections</a><a href="Overlay.png">Roof overlay</a><a href="../ties.csv">Proposed ties</a><a href="../PHOTOS_NEEDED.md">Field list</a></nav>
<script>
const q=s=>document.querySelector(s),v=q('select'),r=q('input');
v.onchange=()=>{q('#detail').src=v.value+'.png';q('#base').src='Block-'+v.value+'.png'};
r.oninput=()=>q('figure').style.setProperty('--cut',r.value+'%');
v.onchange();r.oninput();
</script></html>"""
)
with (ROOT / "SHA256SUMS").open("w") as f:
    for p in [
        ROOT / "model.glb",
        *sorted(out.glob("*.png")),
        *sorted(out.glob("*.glb")),
        ROOT / "ties.csv",
        ROOT / "stations.csv",
        ROOT / "crown.csv",
    ]:
        print(sha(p), p.relative_to(ROOT), sep="  ", file=f)
print("Verified", len(views), "pairs")
