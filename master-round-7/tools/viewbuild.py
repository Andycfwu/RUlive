from base import *
parent=Path('../master-round-6/tools')
def copy(name):return (parent/name).read_text()
cams={}
def camera(k,t,label,a,b,fov,notes):
 def v(q):
  x,z=xz(t,q[:2]);return [round(x,4),q[2]-35,round(z,4)]
 cams[k]=[label,v(a),v(b),fov,notes]
camera('patio','patio','Rutgers Zone',[-5.8,8.45,37.72],[0,2.56,35.65],46,'Twin stair flights descend to a stone seating court. Rise and door positions are provisional. The Round 6 facade is unchanged.')
camera('forecourt','beck','Beck Hall',[-.5,15.1,39.69],[-.55,4.95,38.91],48,'The upper approach follows the forecourt scan. The lower stair and ramp toward Business remain separate.')
camera('library','carr','Carr Library',[-4.66,11.45,37.82],[-1.18,.2,37.68],56,'A curved brick approach meets the high arcade. The lower southwest bank is unchanged.')
camera('commons','dining','Dining Hall',[-.12,14.15,37.25],[0,3.16,36.84],52,'Two planting beds flank the pavers. The racks sit on the outer concrete shoulders.')
camera('terrace','patio','Patio detail',[3.72,5.95,36.96],[-.64,2.87,35.25],57,'Compare the upper café seating with the two lower tables. Three assumed 150 mm rises connect the levels.')
camera('overhead','patio','Patio plan',[0,4.9,45.2],[0,3,35],49,'The court is cut into the lawn. The raised concrete strip meets the projected door positions.')
camera('clubcourt','club','Rutgers Club',[.52,11.4,37.21],[0,2.6,36.74],56,'Brick arrival, concrete edging, ornamental grasses, planter, rack and bench. The original facade and tree remain in place.')
camera('carrside','carr','Carr · side',[5.6,6.7,37.73],[-3.5,1.1,36.44],52,'The paved curve connects to the existing footpath. The mulched island reserves space for the sculpture.')
camera('walk','beck','Beck · seating',[-3.65,13.58,39.34],[-2.52,5.47,38.55],59,'A row of slatted benches follows the walk. Check the taper where the new surface meets the original path.')
Path('build/cameras.json').write_text(json.dumps(cams))
t=copy('template.html').replace('Round 6','Round 7 · Site review').replace('Previous fit','Round 6').replace('Expanded fit','Round 7').replace('Tap terrain for modeled elevation','Tap a site surface for elevation').replace('1120px','1260px')
Path('tools/template.html').write_text(t)
s=copy('view.js').replace('const views={','const views={...FOCUS,').replace("current='east'","current='patio'").replace("if(!views[key])key='east'","if(!Object.hasOwn(views,key))key='patio'")
s=s.replace("changed=model.children.filter(n=>/^Terrain \\/ (Fit |South Lawns|South Walkways)/.test(n.userData.name))","changed=model.children.filter(n=>DIFF.includes(n.userData.name))").replace("changed.length!==8","changed.length!==DIFF.length")
s=s.replace('if(o.isMesh){o.prior','if(o.isMesh&&!/Seating|Furnishings|Planting/.test(o.userData.name)){o.prior')
s=s.replace("camera.position.fromArray(eye);controls.target.fromArray(goal)",'''camera.position.fromArray(eye);controls.target.fromArray(goal)
 const radius=FOCUS[key]?25:410
 sun.target.position.fromArray(goal);sun.position.set(-13,64,-59).multiplyScalar(6).add(sun.target.position)
 Object.assign(sun.shadow.camera,{left:-radius,right:radius,top:radius,bottom:-radius})
 sun.shadow.normalBias=FOCUS[key]?.012:.055;sun.shadow.bias=FOCUS[key]?-.000009:-.00021
 sun.shadow.camera.updateProjectionMatrix();sun.shadow.needsUpdate=true''')
s=s.replace('Tap terrain for modeled elevation','Tap a site surface for elevation').replace('Switch ground to check the east and south limits.','Compare the site changes at the four buildings.').replace('Compare with the previous four-building terrain fit.','Compare with the Round 6 site.').replace("if(innerWidth<650){","if(innerWidth<650){\n  if(FOCUS[key])camera.position.sub(controls.target).multiplyScalar(1.32).add(controls.target)")
s=s.replace(" setupGuide(4147,",Path("tools/finish.js").read_text()+"\n setupGuide(4147,").replace('0xfff7eb,1.89','0xf9ebe1,1.63').replace('0xfff6e9,2.39','0xfff5df,2.12')
Path('tools/view.js').write_text(s)
s=copy('bundle.cjs').replace('../master-round-6-fit/assets/Livingston-fit.glb','../master-round-6/assets/Livingston.glb').replace("'assets/Bridge-study.glb'","'../master-round-6/assets/Bridge-study.glb'")
s=s.replace(' for (const n of doc',""" const log=JSON.parse(read('assets/assembly.json'))
 for (const n of doc""")
s=s[:s.index(' if(!n.getName()')]+' if(!log.modified.includes(n.getName()))n.dispose()\n'+s[s.index(' await doc.transform'):]
s=s.replace("const BRIDGE=", """const DIFF='+JSON.stringify(log.modified.concat(log.added))+',FOCUS='+read('build/cameras.json')+',BRIDGE=""")
Path('tools/bundle.cjs').write_text(s)
