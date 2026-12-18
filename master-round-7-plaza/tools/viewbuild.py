from core import *
parent=Path('../master-round-7/tools')
def copy(name):return (parent/name).read_text()
cams={}
def camera(k,title,eye,goal,fov,notes,frame=False):
 def v(q):return xyz(np.array([*(north(q[:2]) if frame else q[:2]),q[2]])).round(4).tolist()
 cams[k]=[title,v(eye),v(goal),fov,notes]
camera('bowl','Amphitheater',[257.1,629.1,40.75],[237,641,35.88],51,'Four curved courses follow the airborne elevation profile. The lowest course meets the rising walk at both ends.')
camera('square','Central plaza',[-101.95,-131.34,36.86],[-103.4,-113,36.3],63,'Look northeast beside Henry’s Diner. The tables and folded umbrellas now stand on the paved side of the lawn.',True)
camera('paths','Green walk',[210.7,622.73,37.72],[242,628.6,35.85],57,'The walk continues between the green and the Club planting. Light positions and planting extents are approximate.')
camera('crossing','Dining court',[292.3,591.8,40.0],[279,611,35.9],60,'Planted court near Dining. The bridge remains a separate study. Turn it on to see the enclosure.')
camera('field','Photo 0955',[252.4,640.4,36.93],[234.7,642.3,36.75],64,'Approximate field view from the Student Center. Compare the curved joints, coping and upper bed with the photo.')
camera('fan','Upper bed',[246,614,59],[234,643,36.2],48,'A curved aggregate strip reaches the cover. Its alignment follows the aerial image. No phone scan covers this garden.')
camera('avenue','Walk to plaza',[232.6,664.8,38.3],[204,687,37.26],53,'Disc lights and deciduous trees run alongside the walk. Pole heights and positions are estimates.')
camera('lawn','Plaza lawn',[-100.75,-132,36.62],[-96,-104,35.6],61,'The lawn sits between the café and the existing terrace walls. New ornamental grasses edge the walk.',True)
camera('shade','Shade structure',[-109.5,-141.25,38.2],[-99,-134,36.95],51,'Open slats and four posts at the south end of the plaza green. The three rises and rail positions are approximate.',True)
camera('tables','Student Center court',[300.4,583.6,38.4],[310.6,600.6,36.4],57,'A trial layout for the red seating from photo 0962. The original building fronts remain in place.')
Path('build/cameras.json').write_text(json.dumps(cams))
t=copy('template.html').replace('Round 7 · Site review','Round 7 · Plaza and green').replace('>Round 7<','>Plaza pass<').replace('>Round 6<','>Earlier site<')
t=t.replace('>Bridge study</button>','>Bridge</button><button id="dusk" aria-pressed="false">Dusk</button>')
Path('tools/template.html').write_text(t)
s=copy('view.js').replace("'patio'","'bowl'").replace('const radius=FOCUS[key]?25:410','const radius=FOCUS[key]?44:410')
s=s.replace('Compare with the Round 6 site.', 'Compare with the earlier Round 7 site.').replace('Compare the site changes at the four buildings.', 'Explore the green and plaza.').replace('Seating|Furnishings|Planting','Seating|Furnishings|Commons .+Planting|Lights|Shelter|Outdoor cafe').replace("m.name!=='R7_Terrace'","m.name!=='Plaza_Masonry'")
lamps=[]
for row in csv.DictReader(open("assets/placements.csv")):
 if row['item']=='pole light':lamps.append([*xyz(np.array([float(row['E'])-155000,float(row['N'])-187000,float(row['base_H'])+4.05])),1])
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
for n,attrs,ix in glb(host,lambda n:n=='Furniture / Disc lights'):
 if len(ix)!=2232:continue
 pos=attrs['POSITION'][np.unique(ix)]
 tree=cKDTree(pos)
 k,labels=connected_components(tree.sparse_distance_matrix(tree,1.1,output_type='coo_matrix'))
 for i in range(k):
  P=pos[labels==i];lamps.append([*((P.max(0)+P.min(0))/2),0])
s=s.replace("function draw(){","const LAMPS="+json.dumps(lamps)+";\n"+Path("tools/dusk.js").read_text()+"\nfunction draw(){").replace("r.render(scene,camera)","illuminate();r.render(scene,camera)").replace("set(-13,64,-59)","set(-36,70,46)")
Path('tools/view.js').write_text(s)
Path('tools/bundle.cjs').write_text(copy('bundle.cjs').replace('../master-round-6/assets/Livingston.glb','../master-round-7/assets/Livingston.glb'))
