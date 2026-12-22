import bpy, math, os, sys
from mathutils import Vector
OUT = r"E:\port_demo\art\site_preview"; os.makedirs(OUT, exist_ok=True); only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
sc = bpy.context.scene; M = bpy.data.meshes; [bpy.data.objects.remove(o) for o in list(bpy.data.objects)]
for m in bpy.data.materials:
    m.use_nodes = True
def put(n, x, y, z, yaw=0): o = bpy.data.objects.new(n, M[n]); o.location = (x, y, z); o.rotation_euler.z = math.radians(yaw); sc.collection.objects.link(o); return o
g = bpy.data.meshes.new("g"); g.from_pydata([(-900, -900, 0), (900, -900, 0), (900, 900, 0), (-900, 900, 0)], [], [(0, 1, 2, 3)]); g.materials.append(bpy.data.materials["Concrete"]); sc.collection.objects.link(bpy.data.objects.new("g", g))
put("Warehouse_Stage3", 0, 0, 0); put("Warehouse_Stage1", 110, 0, 0); put("Warehouse_Stage2", 220, 0, 0); put("Operations_Stage3", 0, 100, 0); put("Operations_Stage2", 60, 100, 0); put("Operations_Stage1", 120, 100, 0); put("Gate_Finished", 0, -100, 0); put("CrawlerCrane_Base", 100, -100, 0); put("CrawlerCrane_Upper", 100, -100, 1.6); put("BatchPlant", 180, -100, 0); put("RebarYard", 230, -100, 0); put("MaterialStacks", 90, -130, 0); put("YardClutter", 110, -130, 0); put("LightTower", 104, -124, 0); put("Barriers", 100, -138, 0); put("TowerCrane_Mast", 85, 80, 0); put("TowerCrane_Jib", 85, 80, 45); put("RailTrack", 0, -130, 0); put("LightMast", -40, -80, 0); put("Tripod", 118, -134, 0); put("SandPile", 260, -60, 0); put("PileStack", 140, -134, 0); put("Quay_Deck", 300, -200, 0); put("Quay_Beams", 350, -200, 0); put("Quay_Piles", 400, -200, 0); put("Tile_Utilities", 60, -200, 0)
w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; nt = w.node_tree; bg = next((n for n in nt.nodes if n.type == "BACKGROUND"), None) or nt.nodes.new("ShaderNodeBackground"); bg.inputs[0].default_value = (.45, .6, .85, 1); bg.inputs[1].default_value = .7
s = bpy.data.objects.new("s", bpy.data.lights.new("s", "SUN")); s.data.energy = 4; s.data.angle = .01; s.rotation_euler = (math.radians(58), 0, math.radians(-40)); sc.collection.objects.link(s)
c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(c); sc.camera = c; c.data.clip_end = 3000
r = sc.render; r.engine = "CYCLES"; p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "OPTIX"; p.get_devices(); [setattr(d, "use", True) for d in p.devices]; sc.cycles.device = "GPU"; sc.cycles.samples = 48; sc.cycles.use_denoising = True; r.resolution_x, r.resolution_y = 1280, 720; r.image_settings.file_format = "JPEG"; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .4
V = dict(ware=((-30, -48, 7), (0, -20, 6), 26), dock=((-22, -33, 3), (-36, -20, 3.4), 30), ops=((-34, 58, 9), (2, 98, 17), 26), opsb=((40, 62, 12), (90, 100, 13), 24), gate=((-24, -124, 4), (0, -100, 5), 24), crane=((84, -120, 4), (108, -96, 17), 22), plant=((158, -128, 7), (180, -98, 9), 26), site=((86, -142, 3.6), (104, -127, 1), 26), frame=((60, -40, 8), (150, 0, 7), 24), quay=((330, -226, 14), (360, -185, 2), 26))
for n, (a, b, f) in V.items():
    if only and n not in only: continue
    c.location = a; c.data.lens = f; c.rotation_euler = (Vector(b) - Vector(a)).to_track_quat("-Z", "Y").to_euler(); r.filepath = os.path.join(OUT, n + ".jpg"); bpy.ops.render.render(write_still=True)
print("PREVIEW_OK")
