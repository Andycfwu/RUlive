from frame import *
p=root/'campus-map/public/places.json'
places=json.loads(p.read_text())
def shot(k,e,t,f=59):return [k,*gl([e,t]).round(6).tolist(),f]
places['LSH']['approach']=[
 shot('Tillett circle',[-14,-4.16,37.70],[7.5,-.65,39.65],65),
 shot('From Tillett',[-34.0,-4.15,38.03],[-33.99,17.89,39.63],63),
 shot('Main entrance',[-29.55,16.62,38.45],[-36.55,17.91,38.8],61),
 shot('Covered walk',[-20.14,18.25,38.4],[-20.16,39.02,39.29],64),
 shot('A-Wing Classrooms',[24.58,23.12,38.45],[24.15,31.3,38.52],63),
 shot('East passage',[22.62,14.43,38.46],[44.54,14.32,38.36],63),
 shot('Umbrella tables',[-11.12,-5.24,37.63],[-1.08,-11,37.25],67),
 shot('Small circle',[43.18,-48.48,38.02],[63.7,-30.94,39.74],62),
 shot('Quads entrance',[80.19,-54.44,38.45],[86.62,-55.55,38.36],65),
 shot('Quads fork',[94.7,-61.37,38.38],[77.68,-59.18,38.92],65),
 shot('Both circles',[20,-64,111],[20,-4,35.94],58),
 shot('Paths from Tillett',[27.24,-26.79,38.01],[26.16,14.36,40.22],64),
 shot('Across the court',[-20.4,-3.18,37.76],[5.15,-4.5,38.47],60),
 shot('Tillett steps',[-5.21,-28.39,38.06],[1.5,-28.84,35.45],73),
 shot('Tillett doors',[31.23,-39.12,38.1],[19.76,-39.9,38.30],62),
 shot('Circle from above',[-21.4,-25,54],[.14,2.69,36.17],59)]
p.write_text(json.dumps(places,indent=1,ensure_ascii=False))
