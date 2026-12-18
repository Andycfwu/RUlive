from data import *
import os
packet=PK/'sources'
s=rows(packet/'sources.csv')
date='2026-12-17'
def rel(p):return os.path.relpath(p,ROOT)
for r in s:
    if '://' not in r['url_or_path']:r['url_or_path']=rel((packet/r['url_or_path']).resolve())
    r['checked_date']=date
def add(k,provider,title,url,view,feature,confidence,limits,captured='',published=''):
    path=url if isinstance(url,Path) else None
    s.append(dict(zip(s[0].keys(),['4147-'+k,'4147',provider,title,rel(path) if path else url,captured,published,date,view,feature,'Observed',confidence,limits,'Local reference only',provider,sha(path) if path else ''])))
ru='Rutgers University Libraries'
add('P03',ru,'Exterior of Carr Library with students and book sculpture','https://www.libraries.rutgers.edu/sites/default/files/2021-05/Exterior%20of%20Carr%20Library%20with%20Students%20and%20Book%20Sculpture.JPG','NE full front','Book, seated figure, curve and arcade','high','Different sign state. Date unknown')
add('P04',ru,'Full size P01','https://www.libraries.rutgers.edu/sites/default/files/2021-06/carr%20library%20exterior%202021.JPG','NE recess','Sightlines, rails, coffers','high','Leaf schedule provisional')
add('R04',ru,'June 2017 Quick Takes','https://agenda.libraries.rutgers.edu/quick-takes-on-events-and-news-june-2017/','Entrance landmark','Don Quixote with a Flower','medium','No bearing','', '2017-06')
for k in ('0929','0934'):
    add('N'+k,'Owner, private','IMG_'+k,TOP/('research/livingston/field/2026-12-16-night/originals/IMG_'+k+'.HEIC'),'NW from Dining','Upper slit, piers and tall glazing','high','Oblique, glare, vegetation. Do not distribute.','2026-12-16')
add('O','NJOGIS','2025 ortho',TOP/'phase-1a/cache/H8D8_SE.tif','All sides','Route and projected outlines','high','Parallax and foliage','2025')
add('L','USGS','H8D8',TOP/'phase-1a/cache/H8D8.laz','Full tile crop','Non-withheld laser returns','high','No direct sill control','2023-04-18')
add('S','RUlive research','4147 surface cells',M/'surface_cells.csv','Campus grid','Height patch support','high','Sample medians','2023-04-18')
for k,p in [('H5',MASTER),('H6',FIT)]: add(k,'RUlive',p.name,p,'Host export','Actual triangles excluding Datum','high','Fit is a comparison only')
add('V01','Walk Around','【4K60】 Walking - Rutgers University-New Brunswick, Livingston Campus','https://www.youtube.com/watch?v=xCI4uv9-J_U','14:48–15:24, 17:01','North corner and junction','medium','Door not countable','','2021-08-15')
add('V02','Rutgers Athletics','Rutgers Virtual Campus Tour | Livingston Campus','https://www.youtube.com/watch?v=EXzCJ2sMs7k','00:10–01:31 samples','Faces Dining','high','No confirmed Carr detail','','2021-01-08')
table('sources.csv',' '.join(s[0]),[r.values() for r in s])
