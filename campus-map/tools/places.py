"""Save the review cameras once. Future GLBs use these same campus coordinates."""
import json,numpy as np,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parents[2])
read=lambda s:json.loads(Path(s).read_text())
dirs=read('master-round-7-combined/inputs.json')['models']
data={}
def place(id,name,pos,eye,focus,terms=''):
 global views,key
 views=[];key='RUL_'+id
 data[id]={'title':name,'pin':pos,'no':dirs.get(key,[''])[0],'tags':terms,'views':views}
 shot('Overview',eye,focus,45)
def shot(title,eye,target,fov=52):
 views.append([title,np.round(eye,4).tolist(),np.round(target,4).tolist(),round(fov,2)])
def matched(*pairs):
 folder=Path('modeling')/dirs[key][1]
 obj=read(folder/('previews/cameras.json' if key in ['RUL_A','RUL_B','RUL_BECK'] else 'cameras.json'))
 for code,title in pairs:
  cam=obj[code]
  if type(cam)==dict:shot(title,cam['eye'],cam['target'],cam['fov'])
  else:
   def conv(p):
    a=np.radians(36.4);c=np.cos(a);s=np.sin(a);x,y,h=p
    if key=='RUL_BECK':return [-119.314137+.80519385*x+.59301169*y,h-35,267.418247+.59301169*x-.80519385*y]
    return [65+x*c+y*s,h-35,4+x*s-y*c]
   shot(title,conv(cam[0]),conv(cam[1]),cam[2])
old=read('master-round-7-plaza/build/cameras.json')|read('master-round-7/build/cameras.json')
def site(k,title=None):shot(title or old[k][0],*old[k][1:4])
place('LSC','Student Center',[88,15,202],[-16,57,115],[74,4,201],'Livingston LSC Rutgers Zone Joyce Kilmer')
matched(('03-balcony','Rutgers Zone'),('street','Joyce Kilmer'),('01-crossing','Crossing'),('brick-detail','Brick wing'))
site('tables','Outdoor tables')
place('DIN','Dining Commons',[7,16,274],[110,53,245],[11,5,273],'Dining hall Livi Rutgers Club Avenue Eats bridge')
site('commons','Main entrance')
matched(('club','Rutgers Club'),('avenue','Avenue Eats'),('bays','Carr side'),('bridge-nw','Bridge crossing'),('under-se','Underpass'))
place('BECK','Beck Hall',[-103,16,285],[-45,49,208],[-103,6,281],'99 Avenue E F019')
site('forecourt','99 Avenue E')
matched(('Field','Field side'),('Business','Business side'),('Lower','Lower door'),('Crown','Tree clearance'))
place('RBS','Business School',[-210,33,236],[-81,64,332],[-210,12,235],'Rutgers 100 Rock RBS Rockafeller')
for k,name in [('RoadSW','Under 100 Rock'),('Threshold','Lobby'),('Beck','Beck side'),('Parking','Parking screen')]:
 q=read('modeling/round-6/follow-up/cameras.json')['4181-'+k];shot(name,q['eye'],q['target'],q['fov'])
place('CARR','Carr Library',[74,16,325],[126,44,265],[69,5,323],'James Dickson')
site('library','Arcade');site('carrside','Approach')
shot('Southwest bank',[20,15,362],[62,3,341])
place('TILLETT','Tillett Hall',[203,25,405],[80,69,324],[202,9,405],'53 Tillett circle')
matched(('Signed','Signed entrance'),('Circle','Small circle'),('Walk','Covered walk'),('Plaque','53 entrance'),('Towers','Towers'))
place('LSH','Lucy Stone Hall',[281,17,397],[78,127,470],[266,6,398],'LSH Quads A Wing Classrooms')
shot('A Wing',[243.8,3.36,372.4],[280.3,6.7,367.2],37)
shot('Court',[243.8,3.36,372.4],[267,5.1,392.2],37)
shot('South circle',[257,3.6,437],[275.93,5,436.24])
shot('Quads link',[309,30,522],[278,5,475])
place('A','Apartments A',[-68,26,0],[78,73,103],[-56,9,-11],'Livingston Qdoba Henry’s Diner HOJA Kite Key')
matched(('Qdoba','Qdoba'),('Diner','Henry’s Diner'),('Hoja','HOJA'),('SWfront','South passage'),('Clock','Clock'))
place('B','Apartments B',[74,26,-12],[-21,66,120],[77,9,-10],'Livingston Cinema Starbucks 16 Handles')
matched(('Shops','Shops'),('Passage','Passage'),('Stack','Courtyard'),('Parking','Parking side'),('Bay','Glass bay'))
place('C','Apartments C',[186,31,65],[81,74,185],[184,11,62],'Livingston 95 Joyce Kilmer Access')
matched(('Street','Street passage'),('Garden','Garden'),('CourtDoor','Courtyard'),('Corner','Parking corner'))
place('plaza','Central Plaza',[-75,2,53],[-9,36,104],[-76,2,33],'lawn shade Henry’s diner')
for k,title in [('square','Café seating'),('shade','Shade canopy'),('lawn','Terraces')]:site(k,title)
place('green','Amphitheater',[6,2,207],[58,34,185],[3,1,207],'campus green plaza paths streetlights')
for k,title in [('bowl','Stone tiers'),('field','From the walk'),('paths','Green walk'),('avenue','Streetlights'),('crossing','Dining court')]:site(k,title)
snapshot=Path('campus-map/public/places.json')
if snapshot.exists():
 for key,entry in read(snapshot).items():
  if key in data and 'approach' in entry:data[key]['approach']=entry['approach']
Path('campus-map/public/places.json').write_text(json.dumps(data,indent=1,ensure_ascii=False))
