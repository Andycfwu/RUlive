# Shared second UV set for site, separate smart unwrap for architecture.
def bake(obs,label,w,h,planar):
 select(obs)
 for o in obs:
  if not o.data.uv_layers:o.data.uv_layers.new(name='Primary')
  uv=o.data.uv_layers.new(name='Contact')
  o.data.uv_layers.active=uv
  if planar:
   for l in o.data.loops:
    p=local(o.data.vertices[l.vertex_index].co)
    uv.data[l.index].uv=((p.x+74)/170,(p.y+153)/211)
 if not planar:
  bpy.ops.object.mode_set(mode='EDIT')
  bpy.ops.mesh.select_all(action='SELECT')
  bpy.ops.uv.smart_project(angle_limit=1.07,island_margin=.0025,margin_method='FRACTION',scale_to_bounds=True)
  bpy.ops.object.mode_set(mode='OBJECT')
 path=Path('cache/'+label+'.jpg').resolve()
 if not path.exists() or os.getenv('REBAKE'):
  im=bpy.data.images.new(label,width=w,height=h,alpha=False,is_data=True)
  for m in {o.data.materials[0] for o in obs}:
   nt=m.node_tree
   n=nt.nodes.new('ShaderNodeTexImage');n.image=im;n.name=label;n.location=(-900,-530);nt.nodes.active=n
  print('BAKE',label,flush=True)
  bpy.ops.object.bake(type='AO',uv_layer='Contact')
  # Reduce single-ray noise and preserve tight shadows and chart edges.
  pixels=np.empty(h*w*4,dtype='f');im.pixels.foreach_get(pixels);pixels=pixels.reshape(h,w,4)
  a=pixels[:,:,0].copy()
  print(label,'mean',a.mean(),'p99',np.percentile(a,99))
  for _ in range(2):
   a=.47*a+.1325*sum(np.roll(a,s,k) for s in [1,-1] for k in [0,1])
  pixels[:,:,:3]=np.clip(a,0,1)[:,:,None]
  im.pixels.foreach_set(pixels.reshape(-1))
  im.filepath_raw=str(path);im.file_format='JPEG';im.save()
  for m in {o.data.materials[0] for o in obs}:m.node_tree.nodes.remove(m.node_tree.nodes[label])
  bpy.data.images.remove(im)
 im=bpy.data.images.load(str(path));im.colorspace_settings.name='Non-Color';im.pack()
 # Standard Blender exporter occlusion socket uses TEXCOORD_1
 g=bpy.data.node_groups.get('glTF Material Output')
 if g is None:
  g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
  g.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
  g.nodes.new('NodeGroupInput');g.nodes.new('NodeGroupOutput')
 for o in obs:
  o.data.uv_layers.active_index=0;o.data.uv_layers[0].active_render=True
  nt=o.data.materials[0].node_tree
  t=nt.nodes.new('ShaderNodeTexImage');t.image=im;t.location=(-660,-570)
  n=nt.nodes.new('ShaderNodeUVMap');n.uv_map='Contact';n.location=(-890,-570)
  out=nt.nodes.new('ShaderNodeGroup');out.node_tree=g;out.location=(-310,-570)
  nt.links.new(n.outputs['UV'],t.inputs['Vector']);nt.links.new(t.outputs['Color'],out.inputs['Occlusion'])
# Suppress opaque cutout shadows and coincident paint in the static bake.
for o in objects:
 if o.name in ['hedge','shadeleaf','spray'] or o.name.startswith('surface_'):o.hide_render=True
for obj in ['curb_cement','surface_cement']:
 o=O[obj];o.data.materials[0]=o.data.materials[0].copy();o.data.materials[0].name='Aggregate_'+obj
for key in ['walk_soil','walk_slabs','walk_asphalt','walk_paver','walk_turf']:
 o=O[key];o.data.materials[0]=o.data.materials[0].copy();o.data.materials[0].name='Ground_'+key[5:]
bake([o for o in objects if o.name.startswith('walk_')],'Site_AO',2560,3072,True)
bake([O[name] for name in ('brick','metal','deck','cement')],'Facade_AO',2048,2048,False)
for o in objects:o.hide_render=False
