import bpy, sys, math, glob, os
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; x = 0
for f in sorted(glob.glob(r"E:\port_demo\art\hq4\*.glb")):
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f); w = 6.5 if "Worker" not in f else 2.2; x += w / 2
    for o in set(bpy.data.objects) - before: o.location.x += x
    x += w / 2
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND")); bg.inputs[0].default_value = (.7, .75, .8, 1); bg.inputs[1].default_value = .8
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 3; s.rotation_euler = (.9, .2, .5); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.type = "ORTHO"; c.data.ortho_scale = x + 1; c.location = (x / 2, -40, 9); c.rotation_euler = (math.radians(79), 0, 0)
r = sc.render; r.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 32; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 1900, 420; r.image_settings.file_format = "JPEG"; r.filepath = r"E:\port_demo\art\hq4\look.jpg"; bpy.ops.render.render(write_still=True)
