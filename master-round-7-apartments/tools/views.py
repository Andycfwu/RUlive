from frame import *
p=root/'campus-map/public/places.json'
places=json.loads(p.read_text())
def shot(k,e,t,f=59):return [k,*gl([e,t]).round(6).tolist(),f]
places['A']['approach']=[
 shot('Shops to B',[-103.87,-23.93,36.8],[-77,-6.72,38.3],65),
 shot('Qdoba return',[-74.39,-11.1,36.57],[-82,-3.11,37.68],69),
 shot('HOJA terrace',[-110.07,-60.25,36.74],[-114.56,-57.25,37.32],79),
 shot('Shop corner',[-104.5,-15.46,36.73],[-113.78,-5,37.96],69),
 shot('Rear passage',[-139.71,-92.36,37],[-111,-92.37,37.64],62),
 shot('Diner lawn',[-102.95,-129.58,36.73],[-112.87,-105.17,38.6],62),
 shot('Cross to B',[-74.24,-10.55,36.51],[-28.39,-10.57,39.81],65)]
places['B']['approach']=[
 shot('Court walk',[-14.58,33.56,36.77],[28,33.46,37.26],63),
 shot('Court doors',[-19.33,30.83,36.64],[-19.32,39.2,37.57],61),
 shot('Parking doors',[-17.44,63.26,36.85],[-17.94,54.67,37.06],62),
 shot('Parking walk',[19.11,61.52,37.41],[-16.7,55.16,38.4],64),
 shot('Garden to C',[30.78,33.4,38.15],[84.07,33.34,38.56],57),
 shot('Shared garden',[81.32,31.08,38.11],[57,12.07,38.21],66),
 shot('Street to court',[-19.28,-12.44,36.93],[-19.22,31.57,38.46],59),
 shot('Garden deck',[78.99,2.68,39.02],[58.14,24.84,38.62],64),
 shot('Both courts',[65,-51,145],[68,24,36.72],60)]
places['C']['approach']=[
 shot('Courtyard walk',[155.52,12.77,39.02],[157.14,38.94,40.42],66),
 shot('Bike racks',[152.33,22.1,38.96],[167.37,23.41,40.19],64),
 shot('Garden to B',[121.97,33.62,38.87],[97.66,33.52,38.38],58),
 shot('Parking doors',[155.56,66.92,38.94],[155.32,54.8,39.92],61),
 shot('Court doors',[155.45,33.53,38.92],[155.45,39.37,39.1],65),
 shot('95 Joyce Kilmer',[155.78,-9.34,39.18],[155.71,22,40.36],66),
 shot('Terrace lawn',[101.66,30.89,38.15],[137,19.98,38.83],60),
 shot('Path through garden',[103.64,33.3,38.22],[45,33.47,39.06],67)]
p.write_text(json.dumps(places,indent=1,ensure_ascii=False))
