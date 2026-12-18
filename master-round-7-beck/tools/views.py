from frame import *
book=root/'campus-map/public/places.json'
places=json.loads(book.read_text())
def shot(title,eye,target,fov=61):return [title,*np.round(gl([eye,target]),5).tolist(),fov]
places['BECK']['approach']=[
 shot('Lower door',[8.42,2.368,35.514],[8.455,-.25,35.197],61),
 shot('Stairs',[14.01,1.273,36.966],[8.45,1.268,34.813],73),
 shot('Ramp from door',[9.28,1.715,35.69],[9.94,9.88,35.25],64),
 shot('Ramp turn',[10.89,11.545,36.237],[10.72,3.5,35.71],70),
 shot('Upper ramp',[16.91,3.705,36.925],[11.41,3.67,35.675],69),
 shot('Top landing',[17.87,1.85,36.945],[12.5,2.637,35.58],64),
 shot('Ramp overview',[9.33,12.54,50.28],[11.71,6.11,35.89],62),
 shot('Across the rails',[14.55,1.76,36.87],[13.85,4.74,36.04],63),
 shot('From the turn',[9.61,8.104,36.131],[10.61,11.95,35.597],66),
 shot('Bottom landing',[10.664,1.38,35.755],[7.64,1.28,35.097],79)]
book.write_text(json.dumps(places,indent=1,ensure_ascii=False))
