# Periodic relief in Blender's tangent frame. The relief follows existing brick
# courses, concrete panel joints and pavers. Files are packed with the scene.
def surface_maps(key,n,rows,cols,stagger,cut,gain,grain):
 m=bpy.data.materials[key];nt=m.node_tree
 bs=nt.nodes.get('Principled BSDF')
 bs.inputs['Roughness'].default_value=.78 if key!='Ground_asphalt' else .9
 rng=np.random.default_rng(n+rows*5)
 y,x=np.mgrid[0:n,0:n]
 def field(scale):
  source=rng.normal(size=(scale,scale));u=x*scale/n;v=y*scale/n
  i=u.astype(int);j=v.astype(int);u-=i;v-=j
  return (source[j,i]*(1-u)+source[j,(i+1)%scale]*u)*(1-v)+(source[(j+1)%scale,i]*(1-u)+source[(j+1)%scale,(i+1)%scale]*u)*v
 speck=rng.normal(size=(n,n));wear=field(n//4);grainfield=field(n//11)
 deep=field(9)
 Y=(n-1-y)*rows/n;X=x*cols/n+(np.floor(Y)%2*.5 if stagger else 0.)
 distance=np.minimum(abs(X-np.round(X))*n/cols,abs(Y-np.round(Y))*n/rows)
 edge=(distance-cut+.38*wear+.25*grainfield).clip(0,2)*.5
 height=gain*edge+grain*(.54*speck+.61*wear+1.13*grainfield+deep*.8)
 def img(name,pixels):
  a=bpy.data.images.new(name,width=n,height=n,alpha=False,is_data=True)
  a.pixels.foreach_set(np.ascontiguousarray(pixels,dtype='f').reshape(-1))
  path=str(Path('cache/'+name+'.jpg').resolve())
  a.filepath_raw=path;a.file_format='JPEG';a.save();bpy.data.images.remove(a)
  a=bpy.data.images.load(path);a.colorspace_settings.name='Non-Color';a.pack()
  t=nt.nodes.new('ShaderNodeTexImage');t.image=a;t.label=name
  return t
 du=(np.roll(height,1,1)-np.roll(height,-1,1))*.5
 dv=(np.roll(height,1,0)-np.roll(height,-1,0))*.5
 normal=np.stack((du,dv,np.ones_like(dv)),axis=2)
 normal/=np.linalg.norm(normal,axis=2,keepdims=True)
 normal=.5+.5*normal
 a=img(key+'_relief',np.dstack((normal,np.ones((n,n)))))
 a.location=(-930,80)
 normal=nt.nodes.new('ShaderNodeNormalMap');normal.location=(-490,90)
 normal.uv_map=next(o for o in objects if o.data.materials[0]==m).data.uv_layers[0].name
 nt.links.new(a.outputs[0],normal.inputs['Color']);nt.links.new(normal.outputs[0],bs.inputs['Normal'])
surface_maps('brick',768,18,8,True,1.9,1.35,.118)
surface_maps('Ground_slabs',768,3,3,False,.82,.96,.072)
surface_maps('Ground_paver',512,24,12,True,.51,.95,.081)
surface_maps('Ground_asphalt',512,1,1,False,0,0,.138)
# Retain realistic sheen even on small profiles
for k,r,metallic in [('frame',.33,.42),('silver',.26,.64),('alum',.39,.46),('black',.47,.26),('iron',.42,.32),('slate',.61,.16),('red',.61,.06)]:
 b=bpy.data.materials[k].node_tree.nodes.get('Principled BSDF')
 b.inputs['Metallic'].default_value=metallic;b.inputs['Roughness'].default_value=r
