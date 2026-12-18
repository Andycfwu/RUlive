from pathlib import Path
import json
labels={'Approach':'From Carr · approach to the two turns','Threshold':'First bay · former wall and revised sightline','Steps':'Approach from the steps','Reverse':'Looking back toward Carr','Return':'Tower and lower return','Carr':'From the library','Circle':'1035 · wide view of the other entrance','Signed':'1034 · closer and farther right'}
sheets=['Plan']
title='4146   /   Tillett Hall · Entrance E'
def build(title,labels,sheets,study=False):
    root=Path('previews')
    html='''<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1">
<style>*{box-sizing:border-box}body{margin:auto;padding:0 4vw 6em;max-width:1700px;background:#f6f6f1;color:#18353f;font:16px/1.55 system-ui}header{padding:2vw 0}small,a{color:#006859}h1{letter-spacing:-.05em;font-size:clamp(2rem,5vw,4rem);margin:.15em 0}section{display:grid;grid-template-columns:1fr 1fr;gap:.6em}img,video{display:block;width:100%}figure{margin:0;position:relative}b{position:absolute;top:0;left:0;color:white;background:#18353fde;padding:.3em .6em;font-size:.82em}h2{font-size:1.15rem;font-weight:550;margin:2em 0 .65em}h3{color:#a44720}@media(max-width:680px){section{grid-template-columns:1fr}}</style>'''
    html+=f'<title>{title}</title><header><small>LIVINGSTON　 /　 FIELD REVIEW　 /　 17 DEC 2026</small><h1>{title}</h1>Round 7 combined scene · Identical cameras in each comparison · <a href="#plan">Plans and controls ↓</a></header>'
    def fig(path,caption):
        assert (root/path).exists(),path
        return f'<figure><a href="{path}"><img alt="{caption}" src="{path}"></a><b>{caption}</b></figure>'
    html+='<h2>From under the tower · the right turn to 53 Avenue E</h2><section>'+fig('Portico-new.jpg','E · 1031 approach')+fig('Plaque-new.jpg','E · door and sidelight')+'</section>'
    html+='<h2>From the same spot · left toward Lucy Stone, grass ahead</h2><section>'+fig('Left-new.jpg','Left · toward Lucy Stone')+fig('Ahead-new.jpg','Ahead · no direct walk')+'</section>'
    html+='<p>The four cameras above occupy space that was solid in the previous model. The host still shows lawn beneath the tower. Turn left toward Lucy Stone. The clip turns right to the entrance.</p><video controls muted loop src="Move.mp4"></video>'
    for key,name in labels.items():
        html+=f'<h2>{name}</h2><section>'+fig(key+'-prior.jpg','Delivered R4')+fig(key+'-new.jpg','E correction')+'</section>'
    html+='<h2 id="plan">Offline plans and controls</h2>'
    for name in sheets:html+=f'<a href="{name}.png"><img src="{name}.png" alt="{name}"></a>'
    (root/'index.html').write_text(html+'</html>')
if __name__=='__main__':build(title,labels,sheets)
