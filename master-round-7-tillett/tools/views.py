from frame import *
p=root/'campus-map/public/places.json'
places=json.loads(p.read_text())
camera=json.loads((T/'previews/TowerAngle.json').read_text())
def shot(k,e,t,f=59):return [k,*gl([e,t]).round(6).tolist(),f]
places['TILLETT']['approach']=[
 ['Towers walk',camera['eye'],camera['target'],camera['fov']],
 shot('Front columns',[11.1,5.7,38.04],[10.33,-1.52,38.59],69),
 shot('From Carr',[-3,-8.78,38.07],[11.99,-8.62,38.37],66),
 shot('Left to Lucy Stone',[12.1,-8.61,38.08],[12.64,3.7,37.68],69),
 shot('Right to 53',[12.08,-7.30,38.08],[12.08,-12.31,37.89],64),
 shot('Raised beds',[6.87,12.67,38.34],[14.8,5.19,37.63],67),
 shot('Tower approach overhead',[12.01,12.9,68],[11,1,36.21],55),
 shot('From the columns',[12.89,-1.27,38.07],[9.44,9.56,37.61],61)]
p.write_text(json.dumps(places,indent=1,ensure_ascii=False))
