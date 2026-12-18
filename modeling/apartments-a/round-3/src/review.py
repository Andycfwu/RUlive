"""Index and compare actual browser frames. No external requests or live scene."""

from pathlib import Path
from PIL import Image
import hashlib

views = {
    "Pedestrian": "N06 · Kilmer’s Market at eye level",
    "Corner": "N08 / R01 · Inside corner",
    "Key": "R02 · kite+key",
    "Cut": "R03 · The Wright Cut",
    "Return": "R04 · Return glazing",
    "Qdoba": "R05 · Qdoba",
    "East": "R05 / E01 · Outside corner",
    "Under": "N06 · Underside of the shade",
    "Single": "N08 · Estimated single door",
    "Hoja": "N01 · HOJA Asian Fusion",
    "Diner": "S06 · Henry’s Diner",
    "Shops": "Master shop sightline",
    "LongFront": "Northeast wing through trees",
    "PlazaFront": "Full frontage from across the road",
    "FullFront": "Tower and both shoulders",
    "Tower": "Master tower sightline",
    "Street": "Clock from southwest",
    "Clock": "Bridge and clock relief",
    "Detail": "Hands and hub",
    "Apron": "Front landing",
    "Treads": "Low southwest approach",
    "Passage": "Southwest passage",
    "NorthPassage": "Northeast passage",
    "Reverse": "Rear elevation",
}
out = Path("previews")
assert set(Path("browser.txt").read_text().splitlines()[1:]) == set(views) | {"BShops"}
md = """# 4177 · Matched browser views

[Slide between rounds](Compare.html) · [B reference](BShops.png) · [Handoff](../HANDOFF.md)

The pairs use the same camera, light and site. Before shows A in the Round 2 master. After hides that root and loads the independent candidate at identity. Saved audit cameras include the foreground tree and umbrella in Shops. Pedestrian gives the clear approach. The short return faces southwest. These are Chromium WebGL captures at 1120 × 700. See [camera source](../src/site_views.mjs) and [capture log](../browser.txt). The separate B planar reflection pass is outside this comparison.

| View | Round 2 | Round 3 |
| --- | --- | --- |
"""
options = ""
for key, name in views.items():
    for prefix in ["", "Before-"]:
        with Image.open(out / (prefix + key + ".png")) as im:
            assert im.size == (1120, 700)
            im.verify()
    md += f"| {name} | [Before](Before-{key}.png) | [After]({key}.png) |\n"
    options += f'<option value="{key}">{name}</option>\n'
md += """
## Offline diagrams

[Bay schedule](Schedule.png) · [Roof and footprint comparison](Overlay.png) · [Stair and passage fit](Fit.png)
"""
(out / "README.md").write_text(md)
(out / "Compare.html").write_text(
    """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Apartments A · Round 3 review</title>
<style>
body{margin:0 auto;padding:2vw;width:min(94vw,1120px);font:16px system-ui;background:#f7f5f0;color:#202c35}
header,footer{display:flex;gap:16px;align-items:center;justify-content:space-between;flex-wrap:wrap}
h1{font-size:clamp(20px,3vw,30px);letter-spacing:-.04em;margin:0}
small{color:#9a402b;letter-spacing:.09em;font-weight:700}
select{background:white;color:inherit;font:inherit;border:1px solid #bbc3c5;max-width:100%;padding:10px}
figure{position:relative;aspect-ratio:1.6;margin:20px 0;overflow:hidden;background:#dde3e5}
img{width:100%;height:100%;position:absolute;inset:0}
#before{clip-path:inset(0 calc(100% - var(--cut)) 0 0)}
i{height:100%;position:absolute;left:var(--cut);background:white;width:2px;box-shadow:0 0 4px #0005}
input{flex:1;accent-color:#9a402b;cursor:ew-resize;min-width:75px}
a{color:#843824}nav{margin-top:20px;display:flex;gap:20px;flex-wrap:wrap}
</style>
<header><div><small>RUTGERS 4177 &nbsp; / &nbsp; LIVINGSTON</small><h1>Apartments A</h1></div><select aria-label="Camera">"""
    + options
    + """</select></header>
<figure style="--cut:32%"><img id="after" alt="Round 3 candidate"><img id="before" alt="Integrated Round 2"><i></i></figure>
<footer>Round 2<input type="range" value="32" aria-label="Portion of Round 2 visible">Round 3</footer>
<nav><a href="Schedule.png">Bay schedule</a><a href="Overlay.png">Roof comparison</a><a href="Fit.png">Stair fit</a><a href="BShops.png">B reference</a></nav>
<script>
const pick=document.querySelector('select'),slide=document.querySelector('input');
pick.onchange=()=>{document.querySelector('#after').src=pick.value+'.png';document.querySelector('#before').src='Before-'+pick.value+'.png'};
slide.oninput=()=>document.querySelector('figure').style.setProperty('--cut',slide.value+'%');
pick.onchange();slide.oninput()
</script></html>"""
)
with open("SHA256SUMS", "w") as f:
    for p in [Path("model.glb"), *sorted(out.glob("*.png"))]:
        print(hashlib.sha256(p.read_bytes()).hexdigest(), p, sep="  ", file=f)
print("Verified pairs", len(views))
