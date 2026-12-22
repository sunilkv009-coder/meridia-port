"""Generated GLBs -> correct size, facing +X, on the ground, same names as the kit. blender -b --python normalize_models.py -- gen_dir out_dir"""
import bpy, sys, os, math, json
from mathutils import Vector, Matrix
G, O = sys.argv[sys.argv.index("--") + 1:][:2]; os.makedirs(O, exist_ok=True)
# target length along X (m), extra yaw found by inspection, z offset
SPEC = {k: v for k, v in json.load(open(os.path.join(G, "spec.json"))).items()}
rep = {}
for name, sp in SPEC.items():
    src = os.path.join(G, name + ".glb")
    if not os.path.exists(src): continue
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src)
    obs = [o for o in bpy.context.scene.objects if o.type == "MESH"]; o = obs[0]
    me = o.data; me.transform(o.matrix_world); o.matrix_world = Matrix.Identity(4); o.parent = None
    me.transform(Matrix.Rotation(math.radians(sp.get("yaw", 0)), 4, "Z"))
    def bb(): v = [p.co for p in me.vertices]; return Vector([min(c[i] for c in v) for i in range(3)]), Vector([max(c[i] for c in v) for i in range(3)])
    lo, hi = bb(); d = hi - lo; k = sp["size"] / (d.z if sp.get("by") == "z" else d.x); me.transform(Matrix.Scale(k, 4)); lo, hi = bb()
    me.transform(Matrix.Translation((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z + sp.get("z", 0)))); lo, hi = bb()
    if "yz" in sp: me.transform(Matrix.Diagonal((1, sp["yz"][0] / (hi.y - lo.y), sp["yz"][1] / (hi.z - lo.z), 1))); lo, hi = bb()
    o.name = me.name = "SM_" + sp.get("as", name)
    if sp.get("split"):                                      # excavator: undercarriage stays, upper body slews about the track centre
        low = [c.co for c in me.vertices if c.co.z < .05 * (hi.z - lo.z)]; cx = (min(c.x for c in low) + max(c.x for c in low)) / 2; cy = (min(c.y for c in low) + max(c.y for c in low)) / 2
        me.transform(Matrix.Translation((-cx, -cy, 0))); front = max(c.x for c in low) + .15; zc = sp["split"] * (hi.z - lo.z)   # low holds live references, so front is already centred
        import bmesh
        for part, keep_up in (("Base", False), ("Upper", True)):
            m2 = me.copy(); bm = bmesh.new(); bm.from_mesh(m2)
            bm.faces.ensure_lookup_table(); lim = zc
            up = lambda f: f.calc_center_median().z > lim or f.calc_center_median().x > front
            dead = [f for f in bm.faces if up(f) != keep_up]
            bmesh.ops.delete(bm, geom=dead, context="FACES"); bm.to_mesh(m2); bm.free()
            q = bpy.data.objects.new("SM_%s_%s" % (name, part), m2); bpy.context.scene.collection.objects.link(q)
            if keep_up: m2.transform(Matrix.Translation((0, 0, -1.1)))
            bpy.ops.object.select_all(action="DESELECT"); q.select_set(True); bpy.context.view_layer.objects.active = q
            bpy.ops.export_scene.gltf(filepath=os.path.join(O, q.name + ".glb"), use_selection=True, export_format="GLB", export_tangents=False)
    else:
        bpy.ops.object.select_all(action="DESELECT"); o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.export_scene.gltf(filepath=os.path.join(O, o.name + ".glb"), use_selection=True, export_format="GLB", export_tangents=False)
    rep[name] = [round(x, 2) for x in (*(hi - lo), len(me.polygons))]
print("NORMALIZED", json.dumps(rep))
