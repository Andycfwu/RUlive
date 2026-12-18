from frame import *
p=root/'campus-map/public/places.json'
places=json.loads(p.read_text())
def shot(k,e,t,f=59):return [k,*gl([e,t]).round(6).tolist(),f]
places['RBS']['approach']=[
 shot('Beck walk',[96.12,51.32,36.92],[67.63,33.45,41.61],68),
 shot('Rockafeller crossing',[60.5,28.32,37.83],[36,21.8,40.14],69),
 shot('Beck doors',[89.96,9.18,37.69],[79.3,16.18,38.23],62),
 shot('Lobby plaza',[27.08,31.22,38.25],[19.6,45.35,39.62],60),
 shot('Ornamental grasses',[109.55,12.28,37.13],[79.34,11.6,46.14],65),
 shot('Roundabout approach',[54.42,-12.4,37.34],[43.31,22.1,43.85],69),
 shot('Street trees',[54.34,41.72,38.16],[32.69,59.65,42.17],61),
 shot('Toward Beck stairs',[64.19,46.42,38.05],[94.3,47.6,36.67],57),
 shot('Grove and stairs',[76.8,32,65.5],[83,53.34,35.86],60),
 shot('Bike racks',[55.73,5.6,37.73],[58.65,15,37.54],61),
 shot('Upper path',[57.56,78.37,38.61],[101.72,77.77,38.31],57),
 shot('Paver corner',[92.11,.93,37.62],[79.38,.29,38.45],64),
 shot('Across the plaza',[79.43,37.46,37.34],[49.66,20.7,42.57],65)]
p.write_text(json.dumps(places,indent=1,ensure_ascii=False))
