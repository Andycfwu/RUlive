from frame import *
book=root/'campus-map/public/places.json'
places=json.loads(book.read_text())
def shot(title,eye,target,fov=59):return [title,*np.round(gl([eye,target]),5).tolist(),fov]
places['CARR']['approach']=[
 shot('Library entrance',[9.5,15.8,37.43],[6.79,-1,39.10],52),
 shot('Pickup lockers',[8.61,3.26,37.24],[13.41,.18,36.75],45),
 shot('Doors and returns',[8.64,-.63,37.20],[9.12,-7,36.97],47),
 shot('Dining end',[49.26,-3.29,37.13],[32.24,-3.52,41.19],68),
 shot('Cafe seating',[38.26,-2.04,37.23],[31.14,-5.66,36.64],65),
 shot('Tillett end',[-5.19,-2.31,37.10],[6.28,-3.64,36.71],57),
 shot('Library benches',[9.16,1.42,37.24],[4.92,-1.58,36.47],54),
 shot('Sculpture garden',[5.38,8.88,36.98],[4.75,5.22,36.55],52),
 shot('Arcade overhead',[21.24,34,61],[21.19,0,36.2],50),
 shot('Entrance paving',[9.51,10.48,43.74],[8.23,2.43,35.9],59),
 shot('From the doors',[10.55,-5.73,37.26],[8.45,4.71,36.68],76),
 shot('Tillett planting',[-4.29,-6.22,37.12],[-1.83,-13.40,37.98],68),
 shot('Dining planting',[46.71,-4.43,37.03],[43.12,-10.29,37.15],67)]
book.write_text(json.dumps(places,indent=1,ensure_ascii=False))
