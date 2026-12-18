from pathlib import Path
import json
labels={'Street':'Joyce Kilmer · looking toward the court','Soffit':'Steel, slats and glazed crosspiece','Back':'Court · reverse to street','Grille':'Looking up at the court edge','Access':'Separate Access door','Parking':'Parking · rear facade','OuterDoor':'Parking threshold and canopy','Corner':'Parking corner · five-storey wrap','CourtDoor':'Return across the courtyard','Garden':'Greenway · retained west wing','Link':'Garden opening toward B','Rack':'Court glass · site racks excluded','Inside':'Garden passage · retained soffit','East':'Obscured return · baseline'}
sheets=['Plan','Section']
title='4179  /  Apartments C'
def build(title,labels,sheets,study=False):
    root=Path('previews')
    html='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<style>*{box-sizing:border-box}body{margin:auto;padding:0 4vw 6em;max-width:1700px;background:#f6f6f1;color:#18353f;font:16px/1.55 system-ui}header{padding:2vw 0}small,a{color:#006859}h1{letter-spacing:-.05em;font-size:clamp(2rem,5vw,4rem);margin:.15em 0}section{display:grid;grid-template-columns:1fr 1fr;gap:.6em}img,video{display:block;width:100%}figure{margin:0;position:relative}b{position:absolute;top:0;left:0;color:white;background:#18353fde;padding:.3em .6em;font-size:.82em}h2{font-size:1.15rem;font-weight:550;margin:2em 0 .65em}h3{color:#a44720}@media(max-width:680px){section{grid-template-columns:1fr}}</style>'''
    html+=f'<title>{title}</title><header><small>LIVINGSTON　 /　 FIELD REVIEW　 /　 17 DEC 2026</small><h1>{title}</h1>Round 6 expanded scene · Identical cameras · One replacement per view · <a href="#plan">Plans and controls ↓</a></header>'
    def fig(path,caption):
        assert (root/path).exists(),path
        return f'<figure><a href="{path}"><img alt="{caption}" src="{path}"></a><b>{caption}</b></figure>'
    for key,name in labels.items():
        html+=f'<h2>{name}</h2><section>'+fig(key+'-prior.jpg','Round 3')+fig(key+'-new.jpg','Round 4')+'</section>'
    html+='<h2>Walk check  /  Round 3 left and Round 4 right</h2><video controls loop muted src="Move.mp4"></video>'
    if study:html+='<h3>Excluded alternative · same view</h3><section>'+fig('Signed-new.jpg','Candidate')+fig('Study-new.jpg','Shallower wall study')+'</section>'
    html+='<h2 id="plan">Offline plans and controls</h2>'
    for name in sheets:html+=f'<a href="{name}.png"><img src="{name}.png" alt="{name}"></a>'
    (root/'index.html').write_text(html+'</html>')
if __name__=='__main__':build(title,labels,sheets)
