from site_data import uv
import json
v=json.load(open('../master/assets/views.json'))
def shot(name,a,b,lens,center=False):
    def pos(t):
        x,z=uv(*t[:2],center)
        return [x,t[2]-35,z]
    v['shots'][name]=dict(eye=pos(a),target=pos(b),lens=lens)
shot('FrontC',[66,-32,40.1],[111,-4,44.6],26)
shot('Apron',[-99,-73,37.85],[-111,-82,37.0],26)
shot('WalkA',[-109,-92,36.9],[-128,-92,37.6],22)
shot('Entrance',[42,116,38.35],[40,98,38.8],24,True)
shot('Forecourt',[76,9,37.5],[58,23,39.55],18,True)
shot('Center',[51,122,44.5],[41,94,42],21,True)
v['shots']['Campus'].update(eye=[-80,278,484],target=[62,0,108],lens=26.7)
v['shots']['Site'].update(eye=[55,620,94],target=[55,0,94])
json.dump(v,open('assets/views.json','w'),indent=2)
