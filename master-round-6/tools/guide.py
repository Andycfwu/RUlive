from pathlib import Path
import json,math,os
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
from reportlab.lib.colors import HexColor as C
os.chdir(Path(__file__).resolve().parents[1])
d=json.loads(Path('build/maps.json').read_text())
for name,style in [('A',''),('B',' Bold')]:fm.registerFont(TTFont(name,'/System/Library/Fonts/Supplemental/Arial'+style+'.ttf'))
W,H=420,750
pdf=Canvas('output/pdf/Livingston-Field-Guide.pdf',pagesize=(W,H),pageCompression=1)
pdf.setTitle('Livingston | Field guide for photos and Scaniverse')
pdf.setAuthor('RuLive')
navy='#142E40';red='#B3193E';teal='#006962';slate='#44596A';white='#FFFFFF';dark='#182D39'
def text(x,y,t,size=12,font='A',color=dark,align='left'):
 pdf.setFillColor(C(color));pdf.setFont(font,size)
 w=fm.stringWidth(t,font,size)
 if align=='center':x-=w/2
 if align=='right':x-=w
 if x<-1 or x+w>421:print('width',page,t)
 pdf.drawString(x,y,t)
def box(x,y,w,h,col):
 pdf.setFillColor(C(col));pdf.rect(x,y,w,h,stroke=0,fill=1)
def wrap(x,y,s,width,size=12.3,leading=15,font='A',color=dark):
 for line in simpleSplit(s,font,size,width):
  text(x,y,line,size,font,color);y-=leading
 return y
def check(x,y,key):
 pdf.acroForm.checkbox(name=key,tooltip=key,x=x,y=y,size=15,buttonStyle='check',borderWidth=1,borderColor=C('#587484'),fillColor=C(white),textColor=C(teal),checked=False,forceBorder=True)
def dot(pt,name,col=red,r=10):
 x,y=pt;pdf.setLineWidth(1.4);pdf.setStrokeColor(C(white));pdf.setFillColor(C(col));pdf.circle(x,y,r,fill=1,stroke=1)
 text(x,y-3.6,str(name),10.6,'B',white,'center')
def arrow(q,t,col):
 x,y=q;u,v=t;dist=math.hypot(u-x,v-y)
 dx,dy=(u-x)/dist,(v-y)/dist
 for color,width in [(white,5),(col,2.4)]:
  pdf.setStrokeColor(C(color));pdf.setLineWidth(width);pdf.setLineCap(1)
  pdf.line(x,y,u,v)
  for k in [-1,1]:pdf.line(u,v,u-7*dx+3.5*k*dy,v-7*dy-3.5*k*dx)
def chart(ids,bounds,arrows,labels=[],overview=False):
 x0,y0,x1,y1=bounds
 L,B,w,h=16,391,388,260
 s=min(w/(x1-x0),h/(y1-y0))
 def pt(x,y):return (L+w/2+s*(x-(x0+x1)/2),B+h/2+s*(y-(y0+y1)/2))
 pdf.saveState();p=pdf.beginPath();p.rect(L,B,w,h);pdf.clipPath(p,stroke=0)
 box(L,B,w,h,'#E1ECE3')
 def polys(parts,fill,edge,width):
  pdf.setFillColor(C(fill));pdf.setStrokeColor(C(edge));pdf.setLineWidth(width)
  for part in parts:
   coords=[pt(*t) for t in part[0]]
   xs,ys=zip(*coords)
   if max(xs)<L or min(xs)>L+w or max(ys)<B or min(ys)>B+h:continue
   p=pdf.beginPath()
   for ring in part:
    p.moveTo(*pt(*ring[0]))
    for a in ring[1:]:p.lineTo(*pt(*a))
    p.close()
   pdf.drawPath(p,stroke=1,fill=1,fillMode=0)
 for layer,col,edge in [('park','#D6DDDD','#C2CECF'),('roads','#BCC9CE','#BAC6CC'),('walk',white,'#C0CFCB')]:polys(d[layer],col,edge,.38)
 for k,parts in d['buildings'].items():
  hi=int(k) in ids
  polys(parts,'#25495D' if hi else '#C1CFD4',navy if hi else '#93A9B4',.75)
 for x,y,title in labels:
  xx,yy=pt(x,y);size=9.5;wid=fm.stringWidth(title,'B',size)
  box(xx-wid/2-3,yy-5,wid+6,13,white);text(xx,yy-2,title,size,'B',navy,'center')
 marks=[]
 for i,(a,b,x,y) in enumerate(arrows):
  q=pt(a,b);t=pt(x,y)
  if min(q[0]-L,L+w-q[0],q[1]-B,B+h-q[1])<11: print('edge',page,i+1,q)
  if any(math.dist(q,old)<22 for old,_,_ in marks):print('near',page,i+1)
  col=red if overview or items[i][0]=='S' else teal
  if not overview:arrow(q,t,col)
  marks.append((q,i+1,col))
 for q,n,col in marks:dot(q,n,col)
 box(375,609,23,35,white);text(386,631,'N',9,'B',navy,'center');arrow((386,614),(386,626),navy)
 M=10 if s>=2.7 else 20 if s>=1.3 else 50 if s>=.7 else 100
 box(21,395,M*s+40,14,white);box(26,401,M*s,1.6,navy);text(30+M*s,399,str(M)+' m',8.7,'B')
 pdf.restoreState()
def head(title,sub):
 pdf.bookmarkPage(str(page));pdf.addOutlineEntry(title,str(page))
 box(0,664,W,86,navy);box(0,664,6,86,red)
 text(20,727,'RULIVE    /    LIVINGSTON      +      17 DEC 2026',10,'B','#C7DEDC')
 text(399,727,str(page).zfill(2)+'   /   13',10,'B',white,'right')
 text(20,697,title,23,'B',white);text(21,676,sub,10.7,'A',white)
def foot():
 box(18,29,384,.6,'#C9D6DA');text(19,13,'Rutgers GIS Services   /   Local field study   /   Approximate viewpoints',8.7,'A',slate)
 if page>1:
  text(401,13,'INDEX',9,'B',red,'right');pdf.linkRect('', '1',(345,0,420,30),relative=0,thickness=0)
 pdf.showPage()
pages=[]
def add(title,sub,ids,bounds,rows,labels=[]):pages.append((title,sub,ids,bounds,rows,labels))
T=d['till']
add('Dining + bridge','4176 / 4160     Start under the glazed span. Capture this crossing once.',[4176,4160],(178,499,352,648),[
('S',(250,631,270,614),'Under the bridge, both ways','From the northwest walk SE, then reverse. Loop past every post foot, both red door banks, fixed glass, paving seam and drain. Tilt up to beams and both wall joints.'),
('P',(307,602,283,620),'Reverse from the court','Look NW under the span, then NE toward the red headers. Step sideways to separate the nearer piers from the colonnade. Include the rail end and fascia steps.'),
('S',(289,606,269,589),'Dining doors and stair','Face SW. Scan jamb to jamb, past both ends of the canopy and out to the brick edge. Include racks, planters and lawn strip. Shoot the glass stair, screen, lights and beam gap in profile.'),
('P',(296,556,276,573),'Arcade facing Carr','Face NW, then pan NE to the stair. Show all openings, lit piers, downpipe and return. From the south walk look north at the service recess and upper ledges.'),
('P',(192,605,221,584),'Rutgers Club side','From Beck face SE, then SW along the canopy. Keep the tree trunk, branch clearance, left sign edge, glazing and entire sill in one sequence.')],[(234,563,'Dining'),(325,634,'Student Center')])
add('Carr Library','4147    /    75 Avenue E     Keep the high entrance and low base separate.',[4147],(250,471,362,583),[
('S',(294,479,306,495),'Low southwest corner first','From the low paved spur face NE. Carry one scan around the downhill corner and up the SE side. Keep both sides of the grade break, wall foot, steps or retaining edge and any lower door.'),
('P',(347,501,319,515),'Reverse from Tillett','Look NW toward that same low corner. Follow the whole wall past the trees. Include the side exits, base, upper slits and roof rim in overlapping frames.'),
('S',(334,569,317,548),'Main entrance on the northeast','Face SW from the curved path. Scan across the recessed doors to both end piers. Keep paving, sill and lawn edge connected. Shoot straight on and from both sides under the ceiling.'),
('P',(289,573,302,559),'High end of the landing','From the Dining crosswalk face SE through the last piers. Look SW down the base. Show the paving joint, lawn, letters and both sides of the drop.'),
('P',(274,560,294,542),'Dining side and landmarks','Face SE by the bike rack for the glass, upper strip and hidden bays. Pan to the seated statue and pale disc stack with one corner in view.')],[(304,527,'Carr')])
add('Tillett Hall','4146    /    53 Avenue E     Keep every upper row in your walking sequence.',[4146],(357,364,521,516),[
('S',T['1A'],'Small circle to the southeast recess','Face NW. Scan from the leading edge toward both back corners, capturing the ceiling, supports, doors and pavement. Show the full depth and any slope. Stay on public paths.'),
('P',T['1B'],'Reverse from the larger circle','Look SW into the same recess. Keep one corner in common. Sweep WSW across the upper walls, then back toward the stepped end. Include the roofline.'),
('S',T['2A'],'Parking side and projecting roof','From the perimeter walk face NE. Scan along the curb, under-edge and possible platform. Include both ends, wall, doors, posts and level change. Reverse NW from the east end.'),
('P',(386,488,401,467),'Portico facing Carr','Face SE to the 53 plaque. Show doors, rail, landing and all window rows. Measure the ground drop across the end pier. Show its base from both sides.'),
('P',T['4A'],'Hedge and high corner','From Towers look SW past both hedge ends. Show both supports at the pavement and their top joints. Step back for all tiers, repeated ribs and corner panels.')],[(439,447,'Tillett')])
add('Lucy Stone Hall','4153    /    54 Joyce Kilmer Avenue     Start at the large circle by Tillett.',[4153],(415,314,588,585),[
('S',(486,483,515,482),'Left brick approach','Follow the left branch from the island toward the brick opening. Scan from pavement up the posts to the underside. Include the sign, doors, wall behind or daylight. Reverse from the public loop.'),
('S',(476,460,504,456),'Right light-colored approach','Return to the island and follow the right path E/SE. Keep a common landmark from scan 1. Include column backs, sill, sign, upper panels and any change of level.'),
('P',(422,568,445,540),'Towers end','Face SE down the low approach. Show both sides of the slope, rail ends, steps or ramp, door letters, all floors and the setback above. Turn SW around the corner.'),
('P',(577,442,530,430),'East and west returns','From the east walk look SW and W along the angled bays. From Tillett face E, then NE into the elbow. Show lower infill, openings, top edge and visible roof returns.'),
('S',(551,343,514,376),'Narrow link toward the Quads','Look NW from the Quads. Scan beside the link for supports, floor, walls or open air. Shoot E and W underneath from public paths and frame both roof joints.')],[(403,436,'Tillett')])
add('Student Center','4160    /    Return from the circles. Skip another isolated wall-tip photo.',[4160],(232,582,410,726),[
('S',(264,681,285,656),'Lawn terrace and balcony','Face SE across the low wall. Scan from one end to the other past both doors. Include every riser, sill, landing edge and wall end. Look SW along the steps for a side profile.'),
('P',(239,638,268,634),'Green roof corner','Face E across the bend with both window walls visible. Step toward the narrow joint and look SE. Capture both shade rows, brackets, corner piers and upper roof edge.'),
('P',(296,695,318,664),'Long brick wing','Look SE, then NE and SW along the three projecting bays. Show doors, small windows, masonry bands and how the wall changes to the glazed corner.'),
('S',(371,707,354,689),'Joyce Kilmer entrance','Start near the wall tip and scan back to the recessed doors along the inner wall. Include the open pier row, paving, curved seat wall end and threshold. Keep the wall and landing connected.'),
('P',(392,622,359,643),'Drive and plaza','From the sidewalk face NW for service doors, vents and roof steps. From the circular court sweep back to the signed entrance and upper shades.')],[(318,638,'Student Center')])
add('Beck Hall','4145    /    From the Dining side, settle whether the lower notch has doors.',[4145],(65,498,203,626),[
('S',(192,520,166,542),'Southeast notch','Face NW from the lot walk. Scan down the slope with both returns visible. Turn SW then NE to show any door, pad, steps, ramp or rail. Show the wall even if solid.'),
('S',(130,602,119,579),'Upper entrance fork','Take the right fork from Business. Face SW to the doors and scan along the capped wall to both pavement levels. Include rail feet, canopy posts, sill, jambs and landing edges.'),
('P',(171,587,144,566),'Long elevation','From the lawn walk face SW. Overlap every tall window stack with ground and parapet visible. Show the slope at the upper corner and the projection above each opening.'),
('P',(109,513,134,546),'Field side','Face NE past both hedge ends. Frame all three rows, low base, vents, lettering and roof screen. Move to an oblique angle for the end supports.'),
('P',(73,609,97,592),'End facing Business','Look SE, then SW along the entrance side. Keep the tree trunk, crown and coping together to resolve the overlap. Show any side doors and roof returns.')],[(129,555,'Beck')])
add('Business School','4181    /    100 Rock     Work from sidewalks. Never stand in the road.',[4181],(-54,522,103,706),[
('S',(-5,552,14,580),'Roundabout toward the span','From the roundabout sidewalk face NE. Scan beside the curb, keeping the pavement, angled feet and lower columns together. Use the sidewalk on each side separately.'),
('P',(61,601,34,583),'Reverse toward the roundabout','From the court face SW. Include the two columns nearest the curb, their heads, glass on both bases, lights, beam underside and any clearance sign.'),
('P',(82,542,55,559),'Smaller base facing Beck','Look NW, then turn toward the roundabout. Include the ground notch, both corners, lower openings and roof boxes. Trace the inclined roof forms from a distance.'),
('P',(81,645,44,631),'Main lobby','From across the road face NW toward the entrance, then walk to the signed door and shoot straight and obliquely. Show recess, rail ends, grade transitions and glazing.'),
('P',(-16,667,12,641),'Parking and north end','Face SE from parking. Look NE along the underside and SW from the north path. Include any separate 100 NORTH door, service threshold, gap and both roof screens.')],[(23,618,'100 Rock')])
add('Apartments A','4177    /    Plaza detour     Focus on storefront changes and both passage exits.',[4177],(75,765,275,959),[
('P',(219,877,202,907),'Shop elbow','From the plaza face NW between Kilmer’s and kite+key. Overlap three bays across the elbow. Show every leaf, number, sign, wall return and post. Turn NE toward Qdoba, including unit 20.'),
('S',(166,803,143,826),'Diner steps','From the plaza look NW. Scan along the stair from one end to the other, including the planter, risers, rails, columns and sill. Take a profile at each end.'),
('P',(106,862,132,844),'Reverse both covered passages','From behind the building aim SE through each opening. Include the landing edge, light fixtures, underside, side jambs and the first paving joint beyond each exit.'),
('P',(259,867,236,891),'Qdoba and clock return','From the roadside sidewalk aim NW, then take a sideways view from the plaza. Frame the step between floors five and six and both roof screens.')])
add('Apartments B','4178    /    Plaza detour     Skip the cinema front. Cover the two rear faces.',[4178],(213,772,412,953),[
('P',(312,861,309,887),'Court behind the cinema','From the court look north through both gaps in the trees. Overlap the entrance, three adjacent windows and the first repeated bays toward the copper end.'),
('S',(326,865,311,887),'Court landing','Walk sideways along the rear approach. Scan the canopy return, post foot, doors, threshold and pavement. Keep an identifiable masonry corner in the scan.'),
('P',(344,927,318,900),'Parking side','From the lot walkway face SW. Walk the visible facade from corner to corner. Include the far left end and both sides of the doors past parked cars.'),
('P',(302,935,306,900),'Upper walls and ends','Back up for all rows above the parking entrance. Take profiles along both ends, keeping the ground slope, masonry bands, canopy and top edge together.')])
add('Apartments C','4179    /    Plaza detour     Connect the street portal to a recognizable corner.',[4179],(330,694,519,873),[
('S',(410,713,427,745),'Joyce Kilmer portal','Face NE across the opening from a public sidewalk. Scan from corner to jamb, covering glass returns, underside, step and paving. Reverse SW from the court for the separate Access entrance.'),
('P',(366,845,387,818),'Garden toward B','Look SE from the greenway at both door groups and the opening. Sight along each jamb. Turn NW from the court for sills, path levels, pier ends, lights and both copper rows.'),
('P',(477,835,451,802),'Outer wing','From the rear path face SW. Capture lower service bays, second and third floors and the taller window rows through the roofline. Repeat from the other end of the path.'),
('P',(486,724,455,743),'Short return','Face NW around the jog. Include both sides of the five-level return and the projecting stacks. Keep a corner in each overlap to identify the building.')])
add('Lynton Towers','4152    /    Optional survey     Tie each tower name to its own entrance.',[4152],(350,515,528,658),[
('P',(481,568,458,593),'North candidate','From the court face NW, then NE into the jog. Keep the plaque, entrance, piers, sill and lights together. Step back for the glazed core, all floors and roof.'),
('P',(437,553,416,579),'South candidate','Face NW from the Lucy Stone side and NE from the southwest walk. Keep name, doors, lower windows and stair turn visible with both landings.'),
('S',(423,636,423,603),'Central connection','Look S from the north walk and N from the court. Record both joints, column feet, underside, lower doors and roof steps. Scan beside the link where publicly accessible.'),
('P',(370,622,394,599),'Long faces','From the Student Center look SE. Repeat from Joyce Kilmer looking SE then SW. Photograph the grade break and full window rows. Count exposed lower levels separately.')])
add('Recreation Center','4154    /    Optional survey     Use the Road 3 fork to identify the building.',[4154],(783,303,926,445),[
('P',(806,428,828,402),'Arrival from Road 3','Look SE across the planted bed. Pan from both gables to the doors on the right. Include the name, circular detail, blue trim, entire sill, rails and both ends of the approach.'),
('S',(796,354,820,380),'Low wing','Face NE from the southwest court. Scan parallel to the landing and reverse from the other end. Show both notches, any open cover, post feet, roof depths and high hall joint.'),
('P',(898,429,873,400),'Northeast side','Face SW from the path. Include service doors, high glazing, vents and the line where the two roof heights meet. Overlap both corners.'),
('P',(908,331,885,358),'Field and southwest faces','From the field face NW, then NE from the southwest court. Take overlapping views from pavement to ridge for panel changes and hidden service openings.')])
page=1
head('Livingston field walk','Tap a stop below to open its map. Start with pages 2-5 if daylight is short.')
chart([4160,4176,4147,4146,4153,4145,4181],(-48,280,609,742),[(x,y,0,0) for x,y in [(248,585),(305,522),(435,437),(515,465),(323,657),(131,562),(23,608)]],overview=True)
text(19,375,'CORE STOPS    /    NUMBERS BELOW MATCH THE MAP',10,'B',red)
for i,name in enumerate(['Dining + bridge','Carr Library','Tillett Hall','Lucy Stone Hall','Student Center','Beck Hall','Business School']):
 x=30+(i%2)*195;y=351-(i//2)*25
 dot((x,y),i+1,red,8.8);text(x+15,y-4,name,12.2,'B',navy)
 pdf.linkRect('',str(i+2),(x-9,y-11,x+169,y+11),relative=0,thickness=0)
text(216,272,'Optional stops below',11,'A',slate)
text(19,247,'DETOURS    /    TAP TO JUMP',10,'B',teal)
for i,label in enumerate(['A','B','C','Towers','Rec']):
 x=[19,74,130,187,305][i];string=['A  p9','B  p10','C  p11','Towers  p12','Rec  p13'][i]
 text(x,227,string,11.5,'B',navy);pdf.linkRect('',str(i+9),(x-2,221,x+fm.stringWidth(string,'B',11.5)+5,242),relative=0,thickness=0)
box(16,45,388,165,'#EDF4F3')
text(28,189,'Four places to scan first',15,'B',navy)
wrap(28,170,'Bridge both ways  /  Carr low corner  /  Tillett recess  /  Lucy Stone court paths. If time remains, add Beck’s lower notch.',358,12.1,15)
wrap(28,132,'Start with a wide photo. Keep a fixed corner and paving in each slow scan. Return to your starting feature. Save separate GLBs and original photos by building and stop number.',358,12.1,15)
wrap(28,78,'Public walks only. Stay clear of roads, service traffic and doors. Skip blocked views. A phone scan gives relative levels.',358,11.1,14,'A',slate)
foot()
for page,(title,sub,ids,bounds,items,labels) in enumerate(pages,2):
 head(title,sub);chart(ids,bounds,[r[1] for r in items],labels)
 text(18,373,'DOT = VIEWPOINT    /    ARROW = AIM    /    USE NEAREST PUBLIC PATH',9.6,'B',slate)
 step=331/len(items)
 for i,(kind,q,title,desc) in enumerate(items):
  y=350-i*step;col=red if kind=='S' else teal
  dot((29,y-1),i+1,col,9)
  text(46,y-5,'SCAN' if kind=='S' else 'PHOTO',10,'B',col)
  text(90,y-5,title,12.7,'B',navy)
  check(385,y-8,'P%02d_%s_%d'%(page,kind,i+1))
  last=wrap(46,y-21,desc,353,11.95,14.2)
  if y-last>step+10:print('tight',page,i+1,round(y-last-step,1))
  if i<len(items)-1:box(45,y-step+11,355,.55,'#D2DFE0')
 foot()
Path('build/places.json').write_text(json.dumps([[i+2,j+1,coord[:2]] for i,(_,_,_,_,rows,_) in enumerate(pages) for j,(_,coord,_,_) in enumerate(rows)]))
pdf.save()
