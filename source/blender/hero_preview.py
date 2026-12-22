import bpy, math, os, sys
from mathutils import Vector
OUT = r"E:\port_demo\art\hero_preview"; os.makedirs(OUT, exist_ok=True); only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sc = bpy.context.scene; M = bpy.data.meshes; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
for m in bpy.data.materials:
    m.use_nodes = True
def put(n, x, y, z, yaw=0): o = bpy.data.objects.new(n, M[n]); o.location = (x, y, z); o.rotation_euler.z = math.radians(yaw); sc.collection.objects.link(o); return o
for x in (-50, 0, 50): put("Quay_Finished", x, 0, 0)
put("STS_Frame", 0, 5, 4.16); put("STS_Trolley", 0, -8, 43.5); put("STS_Frame", 75, 5, 4.16); put("ContainerShip", 40, -22, 0, 180); put("TerminalTruck", 0, 22, 4); put("Container", -3.1, 22, 5.35); put("LashCage", 6, 13, 4); [put("Cone", 3 + i * 1.5, 14.5, 4) for i in range(4)]; put("RTG_Frame", -40, 60, 4); put("Container", -40, 58, 4); put("Container", -40, 58, 6.6)
for i in range(10): [put("Container", 118 * -1 + 40 + i * 13.4, -22 + j * 2.6, 14.2 + h * 2.62, 180) for j in (-6, -5, 5, 6) for h in range(3)]
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None) or nt.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (.45, .6, .85, 1); bg.inputs[1].default_value = .7
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4; s.data.angle = .01; s.rotation_euler = (math.radians(58), 0, math.radians(-40)); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_end = 3000
r = sc.render; r.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 1280, 720; r.image_settings.file_format = "JPEG"; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .4
V = dict(crane=((-34, 48, 9), (4, 4, 24), 24), bogie=((-3, -3.5 + 14, 6.0), (-9.5, 5, 6), 30), truck=((13, 14, 6.2), (1, 22, 5.6), 32), trolley=((14, 4, 44), (0, -6, 40), 34), quay=((-24, 14, 5.7), (20, 2, 9), 24), ship=((-40, -75, 24), (-52, -20, 22), 28), bow=((-140, -60, 12), (-85, -22, 10), 30), box=((8, 14, 6.5), (0, 22, 6.6), 45), rtg=((-22, 40, 8), (-40, 60, 13), 24))
for n, (a, b, f) in V.items():
    if only and n not in only: continue
    c.location = a; c.data.lens = f; c.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler(); r.filepath = os.path.join(OUT, n + ".jpg"); bpy.ops.render.render(write_still=True)
print("PREVIEW_OK")
