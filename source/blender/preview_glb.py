import bpy,sys,math
from mathutils import Vector
src,out=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
o=[x for x in bpy.context.scene.objects if x.type=='MESH']; sc=bpy.context.scene
P=[x.matrix_world@Vector(c) for x in o for c in x.bound_box]; lo=Vector([min(p[i] for p in P) for i in range(3)]); hi=Vector([max(p[i] for p in P) for i in range(3)]); print('BOUNDS',lo[:],hi[:])
c=(lo+hi)/2; R=(hi-lo).length
l=bpy.data.objects.new('s',bpy.data.lights.new('s','SUN')); l.data.energy=4; l.rotation_euler=(.8,.2,.6); sc.collection.objects.link(l)
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True
bg=next(n for n in w.node_tree.nodes if n.type=='BACKGROUND'); bg.inputs[0].default_value=(.7,.75,.8,1)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
sc.render.engine='CYCLES'; sc.cycles.samples=16; sc.cycles.use_denoising=True; sc.render.resolution_x=sc.render.resolution_y=560
for i,a in enumerate((-60,30,135,-90)):
    d=Vector((math.cos(math.radians(a)),math.sin(math.radians(a)),.45)).normalized(); cam.location=c+d*R*1.7; cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler(); sc.render.filepath=out+'_%d.png'%i; bpy.ops.render.render(write_still=True)
