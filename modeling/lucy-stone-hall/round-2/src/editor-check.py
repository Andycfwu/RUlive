from controls import *
import bpy
bpy.ops.wm.open_mainfile(filepath=str(R/'RUL_LSH.blend'))
objects=list(bpy.context.scene.objects)
root,=[o for o in objects if not o.parent]
assert root.name=='RUL_LSH' and np.allclose(root.matrix_world,np.eye(4))
assert all(o.parent==root and o.type=='MESH' and o.name.startswith('RUL_LSH_') for o in objects if o!=root)
assert len(bpy.context.blend_data.images)==0 or not [i for i in bpy.context.blend_data.images if i.filepath and not i.packed_file]
assert all(not o.library for o in objects)
print('Editable scene reopened',root.name,len(objects)-1,'children',sum(len(m.loop_triangles) for m in bpy.data.meshes),'triangles')
im=bpy.data.images['RUL_LSH_RunningBond']
assert im.packed_file and tuple(im.size)==(1024,1024)
print(im.name,im.size[:],im.packed_file.size)
