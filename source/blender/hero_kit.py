"""Close-up quality quay kit. blender -b --factory-startup -t 10 --python hero_kit.py -- E:\\port_demo\\art
Same footprints and names as build_port.py, so layout.json, phases and motion keep working. Units metres."""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); _s = open(os.path.join(HERE, "build_port.py"), encoding="utf-8").read(); exec(compile(_s[:_s.index("\ndef smooth(")], "kit", "exec"))
import bmesh
from mathutils.bvhtree import BVHTree
random.seed(11); U = Vector((0, 0, 1)); CB = "CraneBlue"; pi = math.pi

class H(B):
    """B plus fine parts (kept out of the bevel) and structural helpers."""
    def __init__(s): super().__init__(); s.d = B()
    def box(s, c, d, mat, M=None):
        if min(d) >= .11: B.box(s, c, d, mat, M)
        else: s.d.box(c, d, mat, M)
    def cyl(s, p, q, r, mat, n=None, r2=None): s.d.cyl(p, q, r, mat, n or (8 if r < .06 else 14 if r < .3 else 28), r2)
    def pipe(s, pts, r, mat, n=8):
        for p, q in zip(pts, pts[1:]): s.d.cyl(p, q, r, mat, n)
    def bolt(s, c, ax, r=.035): c = Vector(c); s.d.cyl(c, c + Vector(ax) * .035, r, "SteelGrey", 6)
    def rail(s, pts, h=1.1, mat="LineYellow", t=.024, step=1.5):
        for p, q in zip(pts, pts[1:]):
            p, q = Vector(p), Vector(q); L = (q - p).length
            for k in (h, h * .55): s.d.cyl(p + U * k, q + U * k, t, mat, 8)
            s.d.beam(p + U * .07, q + U * .07, .012, mat, .13)
            n = max(1, round(L / step))
            for i in range(n + 1): c = p.lerp(q, i / n); s.d.cyl(c, c + U * h, t, mat, 8)
    def deck(s, p, q, w, mat="SteelGrey"):
        """Grating walkway: side channels and bars, not a solid plank."""
        p, q = Vector(p), Vector(q); d = q - p; L = d.length; e = d.normalized(); n = e.cross(U).normalized()
        for k in (-1, 1): s.d.beam(p + n * k * w / 2, q + n * k * w / 2, .05, mat, .16)
        s.d.beam(p, q, w - .04, "ConcreteDark", .03)
        for i in range(int(L / .5)): c = p + e * (i + .5) * .5 + U * .02; s.d.beam(c - n * w / 2, c + n * w / 2, .035, mat, .03)
    def girder(s, p, q, w, h, mat=CB, ribs=2.4, splice=11, fl=.1):
        """Fabricated box girder: web, flanges, stiffeners, bolted splices."""
        p, q = Vector(p), Vector(q); d = q - p; L = d.length; M = d.to_track_quat("X", "Z").to_matrix(); P = lambda x, y, z: p + M @ Vector((x, y, z)); R = lambda a: M @ Vector(a)
        s.beam(p, q, w - .06, mat, h - .06)
        for k in (-1, 1): s.d.beam(P(0, 0, k * (h / 2 - .02)), P(L, 0, k * (h / 2 - .02)), w + fl, mat, .045)
        for i in range(1, max(2, int(L / ribs))):
            x = i * L / max(2, int(L / ribs))
            for k in (-1, 1): s.d.beam(P(x, k * (w / 2 - .02), -h / 2), P(x, k * (w / 2 - .02), h / 2), .03, mat, .07) if abs(d.z) < L * .7 else s.d.box(P(x, k * (w / 2 - .01), 0), (.03, .07, h - .05), mat, M)
        if splice and L > splice * .8:
            for i in range(1, max(2, round(L / splice))):
                x = i * L / max(2, round(L / splice))
                for k in (-1, 1):
                    s.d.box(P(x, k * (w / 2 - .005), 0), (1.0, .05, h * .8), mat, M)
                    for a in (-.4, -.25, -.1, .1, .25, .4):
                        for c in range(max(3, int(h / .22))): s.bolt(P(x + a, k * (w / 2 + .018), -h * .36 + c * h * .72 / (max(3, int(h / .22)) - 1)), R((0, k, 0)), .028)
    def gusset(s, c, d, mat=CB):
        s.d.box(c, d, mat); ax = min(range(3), key=lambda i: d[i]); o = [i for i in range(3) if i != ax]
        for k in (-1, 1):
            for a in range(5):
                for e in range(5):
                    if 0 < a < 4 and 0 < e < 4: continue
                    v = [0, 0, 0]; v[ax] = k * d[ax] / 2; v[o[0]] = (a / 4 - .5) * d[o[0]] * .86; v[o[1]] = (e / 4 - .5) * d[o[1]] * .86; n = [0, 0, 0]; n[ax] = k; s.bolt(Vector(c) + Vector(v), n, .04)
    def ladder(s, p, h, nrm, mat="LineYellow", cage=True):
        p, nrm = Vector(p), Vector(nrm); t = nrm.cross(U)
        for k in (-1, 1): s.d.cyl(p + t * .23 * k, p + t * .23 * k + U * h, .025, mat, 8)
        for i in range(int(h / .3)): s.d.cyl(p - t * .23 + U * (i * .3 + .15), p + t * .23 + U * (i * .3 + .15), .014, mat, 6)
        if cage:
            for i in range(int((h - 2.2) / .9) + 1):
                z = U * (2.2 + i * .9); ring = [p + z + t * .36 * math.cos(a) + nrm * (.05 + .7 * math.sin(a)) for a in [pi * j / 8 for j in range(9)]]; s.pipe(ring, .014, mat, 5)
            for a in (.2, .5, .8): v = t * .36 * math.cos(pi * a) + nrm * (.05 + .7 * math.sin(pi * a)); s.d.cyl(p + v + U * 2.2, p + v + U * h, .013, mat, 5)
    def stair(s, p, q, w=.9, mat="SteelGrey"):
        p, q = Vector(p), Vector(q); d = q - p; sd = Vector((-d.y, d.x, 0)).normalized() * w / 2; n = max(3, round(abs(d.z) / .21))
        for k in (-1, 1): s.d.beam(p + sd * k, q + sd * k, .04, mat, .22); s.d.cyl(p + sd * k + U, q + sd * k + U, .022, "LineYellow", 8); s.d.cyl(p + sd * k + U * .55, q + sd * k + U * .55, .018, "LineYellow", 6)
        for i in range(n):
            c = p.lerp(q, (i + .5) / n); s.d.beam(c - sd, c + sd, .26, mat, .03)
            if i % 4 == 0: [s.d.cyl(c + sd * k, c + sd * k + U, .02, "LineYellow", 6) for k in (-1, 1)]
    def text(s, t, loc, size, right, up, mat="LineWhite", fn=None, depth=.012, align="CENTER"):
        cu = bpy.data.curves.new("t", "FONT"); cu.body = t; cu.size = size; cu.align_x = align; cu.align_y = "CENTER"; cu.resolution_u = 4; cu.offset = .014 * size
        if FONT: cu.font = FONT
        o = bpy.data.objects.new("t", cu); bpy.context.scene.collection.objects.link(o); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); r, u, L = Vector(right), Vector(up), Vector(loc); nn = r.cross(u)
        vs = [L + r * v.co.x + u * v.co.y + nn * depth for v in me.vertices]; vs = [fn(v) for v in vs] if fn else vs; s.d.add(vs, [tuple(p.vertices) for p in me.polygons], mat); bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
    def light(s, c, dz=-1):
        c = Vector(c); s.d.box(c, (.55, .42, .14), "SteelGrey"); s.d.box(c + Vector((0, 0, dz * .08)), (.47, .34, .03), "White"); s.d.beam(c, c + U * .35, .05, "SteelGrey")
        for k in range(5): s.d.box(c + Vector((-.2 + k * .1, 0, -dz * .11)), (.02, .38, .09), "SteelGrey")
    def sheave(s, c, r, ax="x", w=.12, mat="SteelGrey"):
        a = Vector((1, 0, 0)) if ax == "x" else Vector((0, 1, 0)); c = Vector(c)
        for k in (-1, 1): s.d.cyl(c + a * k * w / 2, c + a * k * w / 6, r, mat, 30, r * .9)
        s.d.cyl(c - a * w * .8, c + a * w * .8, r * .22, "Rust", 14); s.d.cyl(c - a * w / 6, c + a * w / 6, r * .9, "Rubber", 30)
    def finish(s, name, bevel=.018, livery=None):
        out = bmesh.new(); names = list(s.names) + [n for n in s.d.names if n not in s.names]
        for part, bv in ((s, bevel), (s.d, 0)):
            if not part.f: continue
            me = bpy.data.meshes.new("p"); me.from_pydata(part.v, [], part.f); part.c += [(.5, .3)] * (len(part.f) - len(part.c)); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); buf = []
            for po in me.polygons: buf += [part.c[po.index][0], part.c[po.index][1], 0, 1] * po.loop_total
            ca.data.foreach_set("color", buf); me.polygons.foreach_set("material_index", [names.index(part.names[i]) for i in part.m])
            if bv:
                for n in names: me.materials.append(bpy.data.materials[n])
                ob = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new("b", "BEVEL"); md.width = bv; md.segments = 2; md.limit_method = "ANGLE"; md.angle_limit = math.radians(40); md.use_clamp_overlap = False
                dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(ob); me = m2
            out.from_mesh(me)
        me = bpy.data.meshes.new(name); out.to_mesh(me); out.free(); keep = [q.material_index for q in me.polygons]; me.materials.clear()
        for n in names: me.materials.append(bpy.data.materials[n])
        me.polygons.foreach_set("material_index", keep)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); me.set_sharp_from_angle(angle=math.radians(38))
        uv = me.uv_layers.new(name="UVMap")
        for po in me.polygons:
            nx, ny, nz = map(abs, po.normal)
            for li in po.loop_indices:
                x, y, z = me.vertices[me.loops[li].vertex_index].co; uv.data[li].uv = (x / 4, y / 4) if nz >= nx and nz >= ny else ((y / 4, z / 4) if nx >= ny else (x / 4, z / 4))
        if livery:
            u2 = me.uv_layers.new(name="Livery")
            for po in me.polygons:
                for li in po.loop_indices: u2.data[li].uv = livery(po.normal, me.vertices[me.loops[li].vertex_index].co)
        me.update(); me.use_fake_user = True; KIT[name] = me; print("MESH", name, sum(len(p.vertices) - 2 for p in me.polygons), "tris", flush=True); return me

FONT = None
for f in (r"C:\Windows\Fonts\bahnschrift.ttf", r"C:\Windows\Fonts\arialbd.ttf"):
    if os.path.exists(f): FONT = bpy.data.fonts.load(f); break

# ------------------------------------------------------------ container, origin bottom centre, doors at +X
def container(b):
    L, W, T = 12.192, 2.438, 2.591; C = "BoxRed"; hl, hw = L / 2, W / 2
    def corr(path, z0, z1): vs = [(x, y, z) for x, y in path for z in (z0, z1)]; return vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(path) - 1)]
    for sy in (-1, 1):
        pts, x = [], -hl + .16; n = 42; p = (L - .32) / n
        for i in range(n): pts += [(x + p * a, sy * (hw - .012 - dd)) for a, dd in ((0, 0), (.26, 0), (.5, .036), (.76, .036))]; x += p
        pts.append((x, sy * (hw - .012))); vs, fs = corr(pts, .16, T - .1); b.d.add(vs, fs if sy < 0 else [f[::-1] for f in fs], C)
        b.box((0, sy * (hw - .035), .08), (L - .3, .07, .16), C); b.box((0, sy * (hw - .03), T - .07), (L - .3, .06, .06), C)
        for sx in (-1, 1): b.d.box((sx * 1.03, sy * (hw - .02), .075), (.36, .06, .115), "Rubber")
    pts, y = [], -hw + .14; n = 9; p = (W - .28) / n
    for i in range(n): pts += [(-hl + .04 + dd, y + p * a) for a, dd in ((0, 0), (.3, 0), (.5, .046), (.8, .046))]; y += p
    pts.append((-hl + .04, y)); vs, fs = corr(pts, .16, T - .1); b.d.add(vs, [f[::-1] for f in fs], C)
    vs, x = [], -hl + .2; n = 40; p = (L - .4) / n; ps = []
    for i in range(n): ps += [(x + p * a, T - .018 - dd) for a, dd in ((0, 0), (.35, 0), (.5, .02), (.85, .02))]; x += p
    vs = [(x, y, z) for x, z in ps for y in (-hw + .06, hw - .06)]; b.d.add(vs, [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(ps) - 1)], C); b.d.box((0, 0, .15), (L - .3, W - .14, .03), "Rubber")
    for sx in (-1, 1):
        b.box((sx * (hl - .06), 0, .09), (.11, W - .3, .17), C); b.box((sx * (hl - .06), 0, T - .07), (.11, W - .3, .12), C)
        for sy in (-1, 1):
            b.box((sx * (hl - .075), sy * (hw - .06), T / 2), (.14, .115, T - .25), C)
            for z in (.06, T - .06): b.d.tone = (.3, .95); b.box((sx * (hl - .09), sy * (hw - .082), z), (.178, .162, .118), "Rust"); b.d.box((sx * (hl - .09), sy * (hw - .001), z), (.08, .006, .06), "Rubber"); b.d.box((sx * (hl - .001), sy * (hw - .08), z), (.006, .07, .06), "Rubber"); b.d.tone = None
    X = hl - .03
    for sy in (-1, 1):                                    # doors
        b.box((X - .06, sy * .56, T / 2), (.12, 1.06, T - .34), C)
        for z in (.55, 1.05, 1.55, 2.05): b.d.box((X + .004, sy * .56, z), (.02, .96, .3), C)
        for yy in (.3, .82):
            b.d.cyl((X + .035, sy * yy, .12), (X + .035, sy * yy, T - .1), .017, "SteelGrey", 8)
            for z in (.16, .62, 1.3, 1.95, T - .16): b.d.box((X + .02, sy * yy, z), (.045, .1, .06), "SteelGrey")
            b.d.beam((X + .05, sy * yy, 1.05), (X + .05, sy * (yy - .22 if yy > .5 else yy + .2), 1.0), .03, "SteelGrey", .014)
        for z in (.32, .95, 1.6, 2.25): b.d.box((X + .012, sy * 1.09, z), (.03, .09, .12), C)
        for e in (.02, 1.1): b.d.box((X + .003, sy * e, T / 2), (.012, .025, T - .36), "Rubber")

def livery(n, c):
    x, y, z = c; v = 1 - z / 2.591; T = lambda u0, u1, t: u0 + (u1 - u0) * min(1, max(0, t)); v = min(.995, max(.005, v))
    if abs(n.y) > .45 and abs(y) > 1.15 and abs(x) < 5.95: return (T(0, .5875, (x if y < 0 else -x) / 12.192 + .5), 1 - v)
    if abs(n.x) > .7 and x > 5.9 and abs(y) < 1.1: return (T(.6, .72, y / 2.438 + .5), 1 - v)
    if abs(n.x) > .45 and x < -5.9 and abs(y) < 1.1: return (T(.74, .86, -y / 2.438 + .5), 1 - v)
    return (.95, .5)

b = H(); container(b); b.finish("Container", .006, livery)

# ------------------------------------------------------------ ship-to-shore crane, legs y 0 and 30, x +-9
def bogies(b):
    for y in (0, 30):
        for sx in (-1, 1):
            x0 = sx * 9; b.girder((x0 - 3.4, y, 2.35), (x0 + 3.4, y, 2.35), .9, .8, CB, 1.7, 0)
            for q in (-1.9, 1.9):
                b.box((x0 + q, y, 1.45), (3.1, .62, .62), CB); b.cyl((x0 + q, y - .5, 1.95), (x0 + q, y + .5, 1.95), .2, "SteelGrey")
                for k in (-.85, .85):
                    b.cyl((x0 + q + k, y - .09, .47), (x0 + q + k, y + .09, .47), .45, "Rust", 32); b.cyl((x0 + q + k, y + .07, .47), (x0 + q + k, y + .13, .47), .51, "SteelGrey", 32); b.cyl((x0 + q + k, y - .42, .47), (x0 + q + k, y + .42, .47), .13, "SteelGrey")
                    for s_ in (-1, 1): b.box((x0 + q + k, y + s_ * .27, .75), (.62, .11, .95), CB); [b.bolt((x0 + q + k + .2 * math.cos(a), y + s_ * .33, .47 + .2 * math.sin(a)), (0, s_, 0)) for a in [i * pi / 3 for i in range(6)]]
                if q * sx > 0: b.cyl((x0 + q, y + .45, 1.35), (x0 + q, y + 1.05, 1.35), .22, "SteelGrey"); b.box((x0 + q, y + .6, 1.35), (.5, .3, .5), "CraneRed")
            b.cyl((x0 + sx * 3.75, y, 1.3), (x0 + sx * 4.25, y, 1.3), .17, "Rubber"); b.box((x0 + sx * 3.55, y, 1.3), (.3, .6, .6), "MachineYellow"); b.d.beam((x0 + sx * 3.7, y, .3), (x0 + sx * 3.7, y, 1.0), .5, "MachineYellow", .05)
            b.cyl((x0 + sx * 3.6, y, 3.0), (x0 + sx * 3.6, y, 3.18), .1, "Orange")
def sts(b, top, full):
    bogies(b); T = 39.5
    for y in (0, 30):
        b.girder((-9, y, 4.6), (9, y, 4.6), 1.3, 1.7)
        for k in range(9):
            if abs(k - 4) > 1: b.d.box((-8 + k * 2, y - .72 * (1 if y == 0 else -1), 4.6), (1, .02, .5), "MachineYellow" if k % 2 else "Rubber")
        for sx in (-1, 1):
            x = sx * 9; b.girder((x, y, 2.7), (x, y, min(top, T)), 1.35, 1.5, CB, 2.6, 10); b.gusset((x, y - .8, 4.6), (2.4, .06, 2.6)); b.ladder((x - sx * .2, y + (.95 if y else -.95), 5.6), min(top, T) - 7, (0, 1 if y else -1, 0))
        if top > 38: b.girder((-9, y, T - 1), (9, y, T - 1), 1.2, 1.6)
    for sx in (-1, 1):
        x = sx * 9; b.girder((x, 0, 15), (x, 30, 15), 1.1, 1.5); [b.gusset((x + k * .62, yy, 15), (.05, 2.6, 2.6)) for k in (-1, 1) for yy in (.6, 29.4)]
        b.deck((x + sx * 1.0, .8, 15.8), (x + sx * 1.0, 29.2, 15.8), .9); b.rail([(x + sx * 1.42, .8, 15.85), (x + sx * 1.42, 29.2, 15.85)])
        if top > 38: b.d.cyl((x, .6, 16), (x, 29.4, 38), .42, CB, 28); b.gusset((x, 1.6, 16.6), (.07, 2.2, 1.8)); b.gusset((x, 28.4, 37.2), (.07, 2.2, 1.8)); b.girder((x, 0, T - 1), (x, 30, T - 1), 1.0, 1.3)
    for k in range(6):                                    # landside stair tower
        z0 = 3.4 + k * 5.9; a, c = (10.6, 15.2) if k % 2 else (15.2, 10.6)
        if z0 + 5.9 > top: break
        b.stair((a, 31.2, z0), (c, 31.2, z0 + 5.9)); b.deck((c + (.6 if c > 12 else -.6), 30.6, z0 + 5.9), (c + (.6 if c > 12 else -.6), 31.8, z0 + 5.9), 1.3); b.d.beam((9.6, 30.6, z0 + 5.7), (16.2, 30.6, z0 + 5.7), .16, CB); b.d.beam((9.6, 31.8, z0 + 5.7), (16.2, 31.8, z0 + 5.7), .16, CB)
    for y in (30.6, 31.8): b.d.beam((16.2, y, 1.2), (16.2, y, min(top, 38.6)), .2, CB)
    for y, s_ in ((-.70, -1), (30.70, 1)): b.text("SWL 65 T", (0, y, 4.75), .85, (-s_, 0, 0), U)
    b.box((-9, 31.6, 5.6), (2.6, 1.5, 2.3), "White"); [b.d.box((-9.9 + k * .6, 32.37, 5.6), (.5, .02, 2), "SteelGrey") for k in range(4)]
    b.cyl((-12.4, 31, 6.4), (-12.3, 31, 6.4), 2.6, "MachineYellow", 48); b.cyl((-11.5, 31, 6.4), (-11.4, 31, 6.4), 2.6, "MachineYellow", 48); b.cyl((-12.3, 31, 6.4), (-11.5, 31, 6.4), 2.1, "Rubber", 48); b.cyl((-12.7, 31, 6.4), (-10.6, 31, 6.4), .3, "SteelGrey")
    for a in range(12): b.d.beam((-12.45, 31, 6.4), (-12.45, 31 + 2.5 * math.cos(a * pi / 6), 6.4 + 2.5 * math.sin(a * pi / 6)), .1, "MachineYellow", .05)
    if not full: return
    Z = 41.2
    for sx in (-1, 1):
        x = sx * 3.2; b.girder((x, 46, Z), (x, .9, Z), 1.0, 2.1, CB, 2.2, 11); b.girder((x, -.9, Z), (x, -52, Z), 1.0, 2.1, CB, 2.2, 11); b.gusset((x + sx * .56, 0, Z), (.08, 3.2, 1.7)); b.cyl((x - .8, 0, Z), (x + .8, 0, Z), .28, "SteelGrey")
        b.d.beam((x - sx * .72, 46, Z - 1.02), (x - sx * .72, -52, Z - 1.02), .5, CB, .06); b.d.beam((x - sx * .8, 46, Z - .93), (x - sx * .8, -52, Z - .93), .08, "SteelGrey", .14)
        o = x + sx * 1.15; b.deck((o, 46, Z - .1), (o, -51, Z - .1), .95); b.rail([(o + sx * .46, 46, Z - .06), (o + sx * .46, -51, Z - .06)])
        for y in range(-50, 46, 3): b.d.beam((x + sx * .5, y, Z - .7), (o + sx * .4, y, Z - .16), .07, CB)
        for y in range(-48, 45, 8): b.light((o, y, Z - .75))
        b.d.beam((o + sx * .7, 45, Z - .5), (o + sx * .7, -50, Z - .5), .08, "SteelGrey", .2)
        for k in range(38): yy = -34 + k * 1.8; b.pipe([(o + sx * .7, yy + 1.8 * i / 6, Z - .62 - 1.0 * math.sin(pi * i / 6)) for i in range(7)], .035, "Rubber", 6)
        A = Vector((x * .55, 3, 63.5)); b.girder((sx * 8.4, .3, T), A, 1.0, 1.1, CB, 2.4, 9); b.girder((sx * 8.4, 30, T), A + Vector((0, .6, -.4)), .7, .8, CB, 2.6, 12)
        for y in (-27, -49):
            for q in (-.13, .13): b.cyl(A + Vector((q, -.4, 0)), (x + q, y, Z + 1.5), .075, "SteelGrey", 10)
            b.gusset((x, y, Z + 1.35), (.1, 1.4, 1.1)); mid = A.lerp(Vector((x, y, Z + 1.5)), .5); b.box(mid, (.5, .9, .35), "SteelGrey")
        for q in (-.1, .1): b.cyl(A + Vector((q, .3, 0)), (x + q, 44, Z + 1.4), .07, "SteelGrey", 10)
        b.gusset((x, 44, Z + 1.3), (.1, 1.4, 1.0)); b.ladder((sx * 5.2, 12.2, T + 1), 0.1, (0, 1, 0), cage=False)
        for y in (0, 30): b.gusset((sx * 8.4, y + .1, T), (2.2, .9, .08))
        b.text("MERIDIA PORT", (x + sx * .53, 16, Z), 1.35, (0, sx, 0), U); b.text("STS 04", (x + sx * .53, -20, Z), 1.35, (0, sx, 0), U)
    for y in (45.4, 34, 14, -14, -32, -51.4): b.girder((-3.2, y, Z + .55), (3.2, y, Z + .55), .6, .8, CB, 2, 0)
    b.girder((-1.9, 3, 63.5), (1.9, 3, 63.5), 1.1, 1.3, CB, 1.5, 0); b.deck((-2.6, 3, 64.4), (2.6, 3, 64.4), 2.2); b.rail([(-2.6, 1.9, 64.4), (2.6, 1.9, 64.4), (2.6, 4.1, 64.4), (-2.6, 4.1, 64.4), (-2.6, 1.9, 64.4)])
    [b.sheave((x, 3, 65.2), .55) for x in (-1.2, -.6, .6, 1.2)]; b.cyl((2.2, 3.6, 64.4), (2.2, 3.6, 68), .04, "SteelGrey"); b.cyl((2.2, 3.6, 68), (2.2, 3.6, 68.3), .1, "CraneRed"); b.ladder((-1.9, 4.2, 43), 21, (0, 1, 0))
    # machinery house
    hz = 45.1; b.box((0, 37, hz), (8.6, 14, 5), "White"); b.box((0, 37, hz + 2.6), (9.1, 14.5, .22), "RoofBlue"); b.girder((-4.4, 30.5, 42.4), (4.4, 30.5, 42.4), .5, .5, CB, 2, 0); b.girder((-4.4, 43.5, 42.4), (4.4, 43.5, 42.4), .5, .5, CB, 2, 0)
    for k in range(48): b.d.box((-4.2 + k * .178, 29.98, hz), (.05, .04, 4.8), "White")
    for sx in (-1, 1):
        for k in range(78): b.d.box((sx * 4.32, 30.2 + k * .178, hz), (.04, .05, 4.8), "White")
        for y in (33, 41):
            b.d.box((sx * 4.36, y, hz + .5), (.06, 2.2, 1.4), "SteelGrey"); [b.d.box((sx * 4.41, y, hz - .1 + i * .13), (.06, 2.1, .05), "ConcreteDark") for i in range(10)]
        b.d.box((sx * 4.36, 37, hz - 1.3), (.06, 1, 2.1), CB); b.d.cyl((sx * 4.42, 37.35, hz - 1.4), (sx * 4.42, 37.35, hz - 1.1), .02, "SteelGrey"); b.deck((sx * 4.95, 30, 42.55), (sx * 4.95, 44, 42.55), 1); b.rail([(sx * 5.4, 30, 42.6), (sx * 5.4, 44, 42.6)]); b.text("MERIDIA", (sx * 4.40, 37, hz + 1.75), .95, (0, sx, 0), U, CB)
    b.rail([(-4.4, 30, hz + 2.7), (4.4, 30, hz + 2.7), (4.4, 44, hz + 2.7), (-4.4, 44, hz + 2.7), (-4.4, 30, hz + 2.7)])
    for x, y in ((-2, 34), (2, 34), (0, 40)): b.box((x, y, hz + 3.1), (1.5, 1.5, .9), "SteelGrey"); b.cyl((x, y, hz + 3.55), (x, y, hz + 3.6), .55, "Rubber")
    for x in (-1.6, -.5, .5, 1.6): b.d.cyl((x, 30, 43.2), (x * .5, 3.4, 65.2), .022, "Rubber", 6); b.d.cyl((x * .5, 2.6, 65.2), (x, -50.8, 42.6), .022, "Rubber", 6)
b = H(); sts(b, 24, False); b.finish("STS_Stage1"); b = H(); sts(b, 41, False); b.finish("STS_Stage2"); b = H(); sts(b, 41, True); b.finish("STS_Frame")

def spreader(b, z):
    b.box((0, 0, z), (6.2, 1.1, .5), "MachineYellow"); b.box((0, 0, z + .75), (3.2, 1.5, .55), "CraneRed"); [b.sheave((x, y, z + 1.25), .36, "y") for x in (-1.2, 1.2) for y in (-.45, .45)]
    for sy in (-1, 1): b.girder((-5.9, sy * .42, z - .05), (5.9, sy * .42, z - .05), .26, .42, "MachineYellow", 1.2, 0, .04)
    for sx in (-1, 1):
        b.box((sx * 5.98, 0, z - .1), (.34, 2.44, .42), "MachineYellow"); b.cyl((sx * 3.4, -.2, z + .3), (sx * 4.7, -.2, z + .3), .09, "SteelGrey")
        for sy in (-1, 1):
            b.box((sx * 6.0, sy * 1.14, z - .28), (.26, .22, .3), "SteelGrey"); b.cyl((sx * 6.0, sy * 1.14, z - .5), (sx * 6.0, sy * 1.14, z - .4), .06, "Rust", 10, .035); b.d.beam((sx * 6.13, sy * 1.3, z + .1), (sx * 6.3, sy * 1.45, z - .75), .32, "Orange", .04)
            [b.d.box((sx * (5.2 - k * .5), sy * .56, z - .05), (.25, .015, .38), "Rubber") for k in range(5)]
    b.pipe([(0, .3, z + .9), (.3, .5, z + 2), (.1, .2, z + 4)], .05, "Rubber")
def trolley(b, drop, rail_x, cabin=True):
    for sy in (-1, 1): b.girder((-rail_x, sy * 2.2, .1), (rail_x, sy * 2.2, .1), .5, .7, "MachineYellow", 1.4, 0)
    for sx in (-1, 1): b.girder((sx * rail_x, -2.6, .1), (sx * rail_x, 2.6, .1), .45, .7, "MachineYellow", 1.4, 0); [b.cyl((sx * rail_x - .1, y, .55), (sx * rail_x + .1, y, .55), .3, "SteelGrey") for y in (-2, 2)]
    b.deck((0, -1.4, .45), (0, 1.4, .45), 3.2); [b.sheave((x, y, .75), .4, "y") for x in (-1.2, 1.2) for y in (-.5, .5)]; b.box((1.6, 0, .9), (.9, 1.2, .8), "SteelGrey"); b.rail([(-rail_x, -2.7, .45), (rail_x, -2.7, .45)]); b.rail([(-rail_x, 2.7, .45), (rail_x, 2.7, .45)])
    for x in (-1.55, -.85, .85, 1.55):
        for y in (-.5, .5): b.d.cyl((x, y, .7), (x, y, -drop + 1.3), .02, "Rubber", 6)
    if cabin:
        cx, cy, cz = 0, 5.2, -2.0; W_ = 1.0
        b.box((cx, cy, cz + 1.25), (2.3, 2.7, .14), "White"); b.box((cx, cy + .9, cz - 1.05), (2.2, .8, .13), "White"); b.d.box((cx, cy - .4, cz - 1.05), (2.0, 1.7, .03), "Glass"); b.box((cx, cy + 1.25, cz + .1), (2.2, .12, 2.2), "White")
        for sx in (-1, 1):
            for y in (-1.25, -.1, 1.2): b.d.beam((cx + sx * 1.08, cy + y, cz - 1.1), (cx + sx * 1.08, cy + y, cz + 1.2), .09, "White")
            b.d.box((cx + sx * 1.07, cy - .65, cz + .1), (.02, 1.1, 2.1), "Glass"); b.d.box((cx + sx * 1.07, cy + .55, cz + .5), (.02, 1.2, 1.2), "Glass"); b.d.beam((cx + sx * .95, cy, cz + 1.3), (cx + sx * .95, cy - .6, -.2 + 0), .14, "MachineYellow"); b.d.beam((cx + sx * .95, cy + 1, cz + 1.3), (cx + sx * .95, 2.6, .1), .14, "MachineYellow")
        b.d.box((cx, cy - 1.32, cz + .1), (2.1, .02, 2.1), "Glass"); b.box((cx, cy + .4, cz - .5), (.6, .6, .5), "Rubber"); b.box((cx, cy + .7, cz + .05), (.55, .12, .8), "Rubber"); [b.box((cx + s_ * .55, cy + .25, cz - .3), (.25, .6, .4), "SteelGrey") for s_ in (-1, 1)]; b.box((cx, cy + .6, cz + 1.5), (1.1, .8, .35), "SteelGrey")
    spreader(b, -drop)
b = H(); trolley(b, 10, 2.45); b.finish("STS_Trolley", .012)

# ------------------------------------------------------------ yard gantry
b = H(); R_ = "CraneRed"
for y in (-13, 13):
    b.girder((-6.6, y, 2.2), (6.6, y, 2.2), .9, 1.0, R_, 1.6, 0); b.girder((-5, y, 17.6), (5, y, 17.6), .7, .9, R_, 1.6, 0)
    for x in (-5, 5):
        b.girder((x, y, 2.6), (x, y, 18.6), .85, .95, R_, 2, 8); b.gusset((x, y + (.47 if y > 0 else -.47), 2.6), (1.8, .05, 1.6), R_)
        for k in (-.95, .95):
            b.cyl((x + k, y - .3, .8), (x + k, y + .3, .8), .8, "Rubber", 36); [b.cyl((x + k, y + s_ * .28, .8), (x + k, y + s_ * .33, .8), .46, "White", 28) for s_ in (-1, 1)]; [b.bolt((x + k + .3 * math.cos(a), y + s_ * .33, .8 + .3 * math.sin(a)), (0, s_, 0)) for s_ in (-1, 1) for a in [i * pi / 5 for i in range(10)]]
            for i in range(30): a = i * pi / 15; b.d.box((x + k + .8 * math.cos(a), y, .8 + .8 * math.sin(a)), (.05, .56, .05), "Rubber")
        b.box((x, y, 1.75), (2.6, .5, .3), R_)
    b.d.cyl((-5, y, 3), (5, y, 9.5), .16, R_, 16)
for sx in (-1, 1):
    x = sx * 3.5; b.girder((x, -14.2, 19.6), (x, 14.2, 19.6), .8, 1.7, R_, 2, 9); b.d.beam((x, -14, 20.52), (x, 14, 20.52), .08, "SteelGrey", .14); o = sx * 4.55; b.deck((o, -14, 20.2), (o, 14, 20.2), .95); b.rail([(o + sx * .45, -14, 20.25), (o + sx * .45, 14, 20.25)]); [b.light((o, y, 19.4)) for y in range(-12, 13, 6)]; b.text("RTG 07", (x + sx * .42, 0, 19.6), 1.1, (0, sx, 0), U)
b.box((0, 14.3, 4.2), (6, 1.7, 2.7), "White"); [b.d.box((-2.6 + k * .75, 15.17, 4.2), (.6, .03, 2.2), "SteelGrey") for k in range(8)]; b.cyl((2, 14.3, 5.5), (2, 14.3, 7), .12, "Rubber"); b.ladder((-5.7, -13, 3), 16.5, (-1, 0, 0)); [b.d.box((s_ * 6.65, y, 2.2), (.03, .9, .9), "MachineYellow") for s_ in (-1, 1) for y in (-13, 13)]
b.finish("RTG_Frame"); b = H(); trolley(b, 5, 3.4); b.finish("RTG_Trolley", .012)

# ------------------------------------------------------------ quay bay, 50 m x 40 m
b = H()
for y in (3, 12, 21, 30, 38):
    for i in range(8): b.cyl((-22 + i * 6.28, y, -14), (-22 + i * 6.28, y, 2.4), .55, "SteelGrey" if y < 30 else "Concrete", 20)
for i in range(8): b.box((-22 + i * 6.28, 20, 2.0), (1.4, 39, .9), "Concrete")
b.box((0, 20.3, 3.2), (50, 39.4, 1.6), "Concrete"); b.box((0, .45, 2.3), (50, .9, 2.9), "ConcreteDark")
for y in (5, 35):                                         # crane rail in its slot
    b.d.box((0, y, 4.004), (50, .56, .012), "ConcreteDark"); b.d.box((0, y, 4.02), (50, .2, .04), "Rust"); b.d.box((0, y, 4.09), (50, .05, .12), "Rust"); b.d.box((0, y, 4.16), (50, .1, .045), "SteelGrey")
    for k in range(62): [b.d.box((-24.6 + k * .8, y + s_ * .14, 4.03), (.13, .09, .04), "Rust") for s_ in (-1, 1)]
    for s_ in (-1, 1): b.d.box((0, y + s_ * .3, 4.012), (50, .05, .03), "SteelGrey")
for k in range(32): b.d.box((-24.2 + k * 1.5625, 7.6, 4.012), (1.53, .9, .024), "SteelGrey"); [b.d.box((-24.2 + k * 1.5625 + q, 7.6, 4.026), (.12, .03, .008), "Rust") for q in (-.5, .5)]
b.box((0, .3, 4.14), (50, .42, .28), "Concrete")
for k in range(50): b.d.add([(-25 + k + a, yy, zz) for a, yy, zz in ((0, .085, 4.0), (.5, .085, 4.0), (.75, .085, 4.284), (.25, .085, 4.284))], [(0, 1, 2, 3)], "LineYellow" if k % 2 else "Rubber"); b.d.add([(-25 + k + a, yy, 4.285) for a, yy in ((.25, .1), (.75, .1), (1.0, .5), (.5, .5))], [(0, 1, 2, 3)], "LineYellow")
def chain(b, p, q, n=None):
    p, q = Vector(p), Vector(q); n = n or int((q - p).length / .17); e = (q - p).normalized(); t = e.cross(Vector((0, 1, 0))).normalized(); w = e.cross(t)
    for i in range(n): c = p.lerp(q, (i + .5) / n); a = t if i % 2 else w; b.pipe([c + e * .11 * math.cos(z) + a * .055 * math.sin(z) for z in [2 * pi * j / 8 for j in range(9)]], .017, "Rust", 5)
for x in (-18.75, -6.25, 6.25, 18.75):                     # cone fenders with facing panels
    for z in (1.0, 2.9): b.cyl((x, 0, z), (x, -.95, z), .62, "Rubber", 30, .42)
    b.box((x, -1.1, 1.95), (2.1, .26, 4.0), "SteelGrey")
    for i in range(3):
        for j in range(6): b.box((x - .68 + i * .68, -1.27, .3 + j * .66), (.65, .11, .63), "HullNavy"); [b.bolt((x - .68 + i * .68 + q, -1.3, .3 + j * .66), (0, -1, 0), .03) for q in (-.2, .2)]
    for s_ in (-1, 1): chain(b, (x + s_ * .8, -1.0, 3.9), (x + s_ * 1.3, .05, 4.0)); chain(b, (x + s_ * .95, -1.0, 2.6), (x + s_ * 2.0, .02, 3.1)); chain(b, (x + s_ * .95, -1.0, .8), (x + s_ * 1.9, .02, 1.6))
for x in (-12.5, 12.5): b.ladder((x, -.12, -1.0), 5.4, (0, -1, 0), cage=False); b.d.box((x, .3, 4.29), (.9, .42, .012), "LineYellow")
for x in (-12.5, 12.5):
    b.d.box((x, 12, 4.004), (.9, 5, .01), "ConcreteDark"); [b.d.box((x, 9.6 + k * .12, 4.014), (.86, .05, .016), "SteelGrey") for k in range(41)]
for x, y in ((0, 17), (-20, 26), (20, 26)): b.cyl((x, y, 4.0), (x, y, 4.02), .42, "SteelGrey", 36); b.cyl((x, y, 4.0), (x, y, 4.012), .5, "ConcreteDark", 36)
for y in (3.2, 9.6): b.d.box((0, y, 4.003), (50, .14, .006), "LineYellow")
for y in (13, 17.2, 21.4, 25.6, 29.8): [b.d.box((k * 6.25 - 21.9, y, 4.003), (3, .14, .006), "LineWhite") for k in range(8)]
for k, y in enumerate((15.1, 19.3, 23.5, 27.7)): b.text(str(k + 1), (-23, y, 4.0), 2.0, (0, -1, 0), (1, 0, 0), "LineWhite", depth=.006); b.d.add([(17 + a, y + c, 4.006) for a, c in ((0, -.12), (2.2, -.12), (2.2, -.45), (3.4, 0), (2.2, .45), (2.2, .12), (0, .12))], [tuple(range(7))], "LineWhite")
b.box((0, 10.9, 4.45), (1.1, .5, .9), "White"); b.d.box((0, 10.64, 4.5), (.9, .02, .6), "CraneBlue"); b.box((0, 10.9, 4.04), (1.4, .8, .11), "Concrete"); [b.cyl((s_ * 1.0, 10.9, 4), (s_ * 1.0, 10.9, 5.05), .08, "MachineYellow") for s_ in (-1, 1)]
b.finish("Quay_Finished", .025)

# ------------------------------------------------------------ container ship (bow +X, stacks are instanced separately)
_h = _s[_s.index("def hull("):]; exec(compile(_h[:_h.index("\nb = B()")], "hull", "exec"))
hb = B(); hull(hb, 290, 38, 9, 13, "HullNavy", n=110); tree = BVHTree.FromPolygons([Vector(v) for v in hb.v], hb.f)
def side(sy):
    def f(v): h = tree.ray_cast(Vector((v.x, sy * 60, v.z)), Vector((0, -sy, 0))); return h[0] + Vector((0, sy * .05, 0)) if h[0] else v
    return f
b = H(); b.d.v, b.d.f, b.d.m, b.d.names, b.d.c = hb.v, hb.f, hb.m, hb.names, hb.c; Wm = "White"
for sy in (-1, 1):
    r = (-sy, 0, 0) if sy > 0 else (1, 0, 0); b.text("MERIDIA STAR", (112, 0, 11.2), 2.3, r, U, Wm, side(sy)); b.text("MERIDIA  LINE", (0, 0, 7.2), 6.2, r, U, Wm, side(sy)); b.text("MERIDIA STAR", (-128, 0, 10), 1.7, r, U, Wm, side(sy))
    for x in (-118, 4, 122): [b.text(str(8 + k), (x, 0, .7 + k * 1.0), .5, r, U, Wm, side(sy)) for k in range(5)]
    c = side(sy)(Vector((126, 0, 9))); b.cyl(c - Vector((0, sy * .5, 0)), c + Vector((0, sy * .12, 0)), .9, "Rubber", 28); b.box(c + Vector((0, sy * .3, -1.2)), (.5, .35, 2.6), "Rust"); b.d.beam(c + Vector((-1.4, sy * .3, -1.6)), c + Vector((0, sy * .3, -2.6)), .45, "Rust"); b.d.beam(c + Vector((1.4, sy * .3, -1.6)), c + Vector((0, sy * .3, -2.6)), .45, "Rust")
    pts = []
    for x in range(-140, 118, 2):
        h = tree.ray_cast(Vector((x, sy * 60, 12.4)), Vector((0, -sy, 0)))
        if h[0]: pts.append(Vector((x, h[0].y - sy * .35, 13.0 + 13 * .16 * max(0, x / 145 - .45) ** 1.5)))
    for p, q in zip(pts[::3], pts[3::3]): b.rail([p, q], 1.15, Wm, .028, 2)
    for x in range(-130, 115, 27): b.cyl((x, sy * 17.4, 13), (x, sy * 17.4, 14.1), .2, Wm); b.cyl((x, sy * 17.4, 14.1), (x, sy * 17.4, 14.25), .34, Wm)
for x, y in ((118, -7), (118, 7), (128, 0), (-138, -9), (-138, 9)):           # mooring winches and bitts
    b.box((x, y, 15.2), (3.2, 2.2, .3), "CraneRed"); [b.cyl((x + a, y - .9, 16.1), (x + a, y + .9, 16.1), .55, "Rust", 20) for a in (-.7, .9)]; [b.cyl((x + a, y + s_, 16.1), (x + a, y + s_ * 1.06, 16.1), .85, "CraneRed", 24) for a in (-.7, .9) for s_ in (-.9, .9)]
    for q in (-.5, .5): b.cyl((x + 4, y + q, 14.4), (x + 4, y + q, 16), .25, "Rubber")
b.cyl((132, 0, 14.5), (132, 0, 27), .35, Wm, 16, .16); b.box((132, 0, 24), (.8, 1.6, .5), Wm); b.ladder((131.6, 0, 15), 9, (-1, 0, 0), Wm)
bays = [118 - i * 13.4 for i in range(18) if not -118 < 118 - i * 13.4 < -75]
for x in bays:
    w = 24 if x > 100 else 35; nb = 3; b.box((x, 0, 13.5), (12.9, w + .6, 1.0), "SteelGrey")
    for k in range(nb): b.box((x, (k - 1) * w / nb, 14.06), (12.5, w / nb - .12, .16), "CraneRed"); [b.d.box((x - 5.6 + j * 1.6, (k - 1) * w / nb, 14.17), (.1, w / nb - .3, .05), "CraneRed") for j in range(8)]
    X = x + 6.7                                            # lashing bridge
    if X < -70 and X > -112: continue
    hw = w / 2; ys = [-hw + i * (2 * hw / 10) for i in range(11)]
    for y in ys: b.box((X, y, 17.3), (.26, .22, 6.6), Wm)
    for z in (16.6, 20.5): b.deck((X, -hw, z), (X, hw, z), .85, Wm); b.rail([(X + .42, -hw, z + .05), (X + .42, hw, z + .05)], 1.1, Wm, .02, 3.5); b.rail([(X - .42, -hw, z + .05), (X - .42, hw, z + .05)], 1.1, Wm, .02, 3.5)
    for y, y2 in list(zip(ys, ys[1:]))[::3]: b.d.beam((X, y, 14.2), (X, y2, 16.5), .1, Wm); b.d.beam((X, y2, 16.7), (X, y, 20.4), .1, Wm)
    b.ladder((X + .5, hw - .6, 14.1), 7, (1, 0, 0), Wm, False)
# accommodation
F0, FH, NF = 13.6, 3.0, 8; X0, X1 = -92, -79; HW = 16.5
b.box((-85.5, 0, F0 + FH * NF / 2), (13, 2 * HW, FH * NF), Wm)
for f in range(NF):
    z = F0 + f * FH; b.box((-85.5, 0, z + FH), (13.7, 2 * HW + .9, .16), Wm); b.rail([(X1 + .3, -HW, z + FH + .05), (X1 + .3, HW, z + FH + .05)], 1.05, Wm, .02, 2)
    for y in [-14.8 + k * 2.28 for k in range(14)]: b.d.box((X1 + .015, y, z + 1.65), (.05, .95, 1.0), "SteelGrey"); b.d.box((X1 + .045, y, z + 1.65), (.02, .76, .8), "Glass"); b.d.box((X0 - .015, y, z + 1.65), (.05, .95, 1.0), "SteelGrey"); b.d.box((X0 - .045, y, z + 1.65), (.02, .76, .8), "Glass")
    for sy in (-1, 1):
        for x in (-90, -87.6, -81.2): b.d.box((x, sy * (HW + .015), z + 1.65), (.95, .05, 1.0), "SteelGrey"); b.d.box((x, sy * (HW + .045), z + 1.65), (.76, .02, .8), "Glass")
        b.d.box((-84.4, sy * (HW + .02), z + 1.1), (.9, .06, 2.05), "SteelGrey"); y = sy * (HW + .95); b.deck((-92, y, z + .02), (-79, y, z + .02), 1.5, Wm); b.rail([(-92, y + sy * .72, z + .08), (-79, y + sy * .72, z + .08)], 1.05, Wm, .02, 1.6)
        if f < NF - 1: a, c = (-90.5, -86) if f % 2 else (-86, -90.5); b.stair((a, y, z + .1), (c, y, z + FH), .7, Wm)
zb = F0 + FH * NF; b.box((-85.2, 0, zb + 1.7), (11, 26, 3.2), Wm); b.box((-85.2, 0, zb + 3.5), (12.6, 40, .3), Wm); b.box((-82, 0, zb + .1), (6.5, 40, .25), Wm)
for k in range(17): y = -12 + k * 1.5; b.d.box((-79.64, y, zb + 2.0), (.05, 1.34, 1.35), "Glass"); b.box((-79.68, y + .75, zb + 1.9), (.12, .13, 2.4), Wm)
for sy in (-1, 1): b.box((-79.3, sy * 16.5, zb + .75), (.12, 7, 1.2), Wm); b.box((-82, sy * 19.9, zb + 1.7), (5.4, .12, 3.2), Wm); b.d.box((-82, sy * 19.97, zb + 2.1), (4.6, .03, 1.2), "Glass"); b.cyl((-81, sy * 18.5, zb + 3.7), (-81, sy * 18.5, zb + 4.3), .28, "SteelGrey")
b.box((-86, 0, zb + 5.6), (1.1, 1.1, 4), Wm); b.cyl((-86, 0, zb + 7.5), (-86, 0, zb + 15), .28, Wm, 16, .12); [b.box((-85.6, 0, zb + z), (.35, w, .28), Wm) for z, w in ((8.4, 4.6), (10.6, 3))]; b.d.beam((-86, -3, zb + 9.6), (-86, 3, zb + 9.6), .12, Wm)
for x, y, r in ((-88.5, 7, 1.0), (-88.5, -7, .75), (-83, 9, .5)): b.cyl((x, y, zb + 3.6), (x, y, zb + 4.7), .3, Wm); b.d.loft([[(x + r * math.cos(t) * math.cos(a), y + r * math.cos(t) * math.sin(a), zb + 4.8 + r * .6 + r * math.sin(t)) for a in [i * pi / 12 for i in range(24)]] for t in [-1.35 + j * .3 for j in range(10)]], Wm)
b.rail([(-91, -19.5, zb + 3.66), (-79.2, -19.5, zb + 3.66), (-79.2, 19.5, zb + 3.66), (-91, 19.5, zb + 3.66), (-91, -19.5, zb + 3.66)], 1.05, Wm, .02)
b.box((-106, 0, 25), (10, 12, 23), CB); b.box((-106, 0, 34), (10.1, 12.1, 3), Wm); [b.text("M", (-106, s_ * 6.07, 34), 2.6, (-s_, 0, 0), U, CB) for s_ in (-1, 1)]; [b.cyl((-106 + a, c, 36.4), (-107 + a, c, 40.5), r, "Rubber", 24) for a, c, r in ((-2, -2.5, .7), (-2, 2.5, .7), (1.5, 0, 1.0), (1.5, 3.4, .35), (1.5, -3.4, .35))]
for sy in (-1, 1):                                         # lifeboats
    n = 20; cx, cy, cz = -99, sy * 15.8, 19.5; b.d.loft([[(cx + x, cy + r * 1.35 * math.cos(a), cz + r * 1.55 * math.sin(a)) for a in [2 * pi * i / n for i in range(n)]] for x, r in ((-4.2, .15), (-3.8, .6), (-2.8, .93), (0, 1), (2.8, .93), (3.8, .55), (4.3, .12))], "Orange"); b.box((cx - 2, cy, cz + 1.7), (1.8, 1.4, .9), "Orange"); b.d.box((cx - 1.08, cy, cz + 1.8), (.03, 1.1, .4), "Glass"); b.box((-99, sy * 13.8, 15.8), (11, 6.5, .3), Wm)
    for x in (-102.4, -95.6): b.girder((x, sy * 12, 15.9), (x, sy * 13.4, 22.4), .4, .5, Wm, 2, 0); b.girder((x, sy * 13.4, 22.4), (x, sy * 16.2, 22.6), .35, .45, Wm, 2, 0); b.cyl((x, sy * 15.8, 22.4), (x, sy * 15.8, 21), .03, "Rubber")
b.finish("ContainerShip", .03)

# ------------------------------------------------------------ terminal tractor with skeletal trailer (forward +X), wagon flat, props
def wheel(b, x, y, R=.52, w=.32, s_=1, rim="White"):
    b.cyl((x, y - w / 2, R), (x, y + w / 2, R), R * .97, "Rubber", 36); f = y + s_ * (w / 2 + .005); b.cyl((x, y + s_ * (w / 2 - .06), R), (x, f, R), R * .6, rim, 28, R * .5); b.cyl((x, f, R), (x, f + s_ * .06, R), R * .2, "SteelGrey", 16)
    for i in range(10): a = i * pi / 5; b.bolt((x + R * .38 * math.cos(a), f, R + R * .38 * math.sin(a)), (0, s_, 0), .022)
    for i in range(28): a = i * pi / 14; [b.d.box((x + R * .975 * math.cos(a + o), y + k * w * .3, R + R * .975 * math.sin(a + o)), (.035, w * .3, .035), "Rubber") for k, o in ((-1, 0), (0, .11), (1, 0))]
b = H(); Y = "MachineYellow"
for sy in (-1, 1):
    b.box((5.2, sy * .43, .95), (5.6, .16, .3), "SteelGrey"); wheel(b, 7.1, sy * 1.1, s_=sy); [wheel(b, 3.6, sy * q, s_=sy) for q in (.82, 1.16)]
    b.box((-3.1, sy * .48, 1.18), (13.4, .14, .36), "CraneRed"); [wheel(b, x, sy * q, s_=sy) for x in (-6.4, -7.7) for q in (.82, 1.16)]
    b.box((5.3, sy * .95, .85), (1.4, .5, .55), "SteelGrey"); b.d.beam((4.4, sy * 1.2, 1.18), (2.9, sy * 1.2, 1.18), .5, "Rubber", .05); b.d.box((8.33, sy * .85, 1.05), (.05, .3, .2), "White"); b.d.box((-9.85, sy * .9, 1.0), (.05, .36, .14), "CraneRed"); b.d.beam((-8.7, sy * .95, .4), (-8.7, sy * .95, .95), .5, "Rubber", .02)
b.box((7.6, 0, 1.15), (1.5, 2.45, .85), Y); b.box((8.4, 0, .75), (.22, 2.5, .4), "Rubber"); [b.d.box((8.37, 0, 1.15 + k * .07), (.03, 1.1, .03), "Rubber") for k in range(6)]; b.box((6.7, .3, 1.6), (1.0, 1.7, .25), Y)
cx, cy = 7.2, -.3                                          # offset cab
b.box((cx, cy, 3.02), (1.75, 1.65, .13), Y); b.box((cx, cy, 1.65), (1.7, 1.6, .24), Y); [b.d.beam((cx + a * .8, cy + s_ * .75, 1.7), (cx + a * .72, cy + s_ * .75, 3.0), .1, Y) for a in (-1, 1) for s_ in (-1, 1)]; [b.d.box((cx + a * .77, cy, 2.4), (.02, 1.42, 1.1), "Glass") for a in (-1, 1)]; [b.d.box((cx, cy + s_ * .755, 2.4), (1.45, .02, 1.1), "Glass") for s_ in (-1, 1)]; b.box((cx - .2, cy, 2.0), (.5, .5, .5), "Rubber"); b.box((cx - .42, cy, 2.35), (.13, .5, .7), "Rubber"); b.d.cyl((cx + .35, cy, 2.05), (cx + .3, cy, 2.13), .2, "Rubber", 20)
b.cyl((cx, cy, 3.1), (cx, cy, 3.24), .1, "Orange"); b.cyl((6.0, .9, 1.4), (6.0, .9, 3.2), .08, "SteelGrey"); [b.d.beam((cx + .85, cy + s_ * .85, 2.7), (cx + 1.05, cy + s_ * 1.15, 2.7), .03, "Rubber") or b.box((cx + 1.05, cy + s_ * 1.2, 2.55), (.12, .2, .42), "Rubber") for s_ in (-1, 1)]; b.cyl((3.6, 0, 1.15), (3.6, 0, 1.25), .5, "Rust"); b.text("T 21", (8.36, .6, 1.42), .28, (0, 1, 0), U, "Rubber"); b.text("T 21", (7.6, -1.23, 1.3), .4, (1, 0, 0), U, "Rubber")
for x in (-9.2, -5, -1, 3.0): b.box((x, 0, 1.24), (.2, 2.42, .22), "CraneRed"); [b.box((x, sy * 1.17, 1.33), (.28, .12, .36), "MachineYellow") for sy in (-1, 1)]
b.finish("TerminalTruck", .014)
b = H()
for x in (-10.5, -8.7, 8.7, 10.5):
    for sy in (-1, 1): b.cyl((x, sy * .72, .46), (x, sy * .86, .46), .46, "Rust", 32); b.box((x, sy * 1.0, .5), (.5, .2, .4), "SteelGrey")
    b.cyl((x, -.9, .46), (x, .9, .46), .08, "Rust")
for x in (-9.6, 9.6): [b.box((x, sy * 1.0, .72), (2.6, .16, .3), "SteelGrey") for sy in (-1, 1)]; b.box((x, 0, .75), (.5, 2.1, .35), "SteelGrey"); [b.cyl((x + q, sy * 1.0, .85), (x + q, sy * 1.0, 1.08), .11, "Rust") for q in (-.3, .3) for sy in (-1, 1)]
for sy in (-1, 1): b.girder((-12.6, sy * 1.12, 1.0), (12.6, sy * 1.12, 1.0), .14, .55, "Rust", 1.6, 0, .08)
for k in range(15): b.box((-12.4 + k * 1.77, 0, 1.15), (.18, 2.2, .2), "Rust")
for s_ in (-1, 1): b.box((s_ * 12.7, 0, 1.05), (.2, 2.6, .4), "SteelGrey"); [b.cyl((s_ * 12.8, sy * .85, 1.05), (s_ * 13.2, sy * .85, 1.05), .2, "Rubber") for sy in (-1, 1)]; b.box((s_ * 13.1, 0, .95), (.5, .25, .35), "Rust")
for i in (1, 2, 3): b.finish("RailWagon_%d" % i, .012)
b = H()                                                    # lashing gear cage
for x in (-1.1, 1.1): [b.box((x, y, .65), (.11, .11, 1.3), "CraneBlue") for y in (-.55, .55)]
for z in (.15, .7, 1.25): [b.d.cyl((-1.1, y, z), (1.1, y, z), .03, "CraneBlue") for y in (-.55, .55)]; [b.d.cyl((x, -.55, z), (x, .55, z), .03, "CraneBlue") for x in (-1.1, 1.1)]
b.d.box((0, 0, .15), (2.2, 1.1, .04), "Rust"); [b.d.cyl((random.uniform(-.9, -.2), random.uniform(-.45, .45), .2 + k * .025), (random.uniform(.2, 1.3), random.uniform(-.45, .45), .25 + k * .03), .02, "SteelGrey", 6) for k in range(26)]; [b.d.box((random.uniform(-.9, .9), random.uniform(-.4, .4), .25 + random.random() * .3), (.17, .11, .13), "Rust", Matrix.Rotation(random.random() * 3, 3, "Z")) for k in range(34)]; b.finish("LashCage", .01)
b = H(); b.d.box((0, 0, .02), (.38, .38, .04), "Rubber"); b.d.cyl((0, 0, .04), (0, 0, .28), .14, "Orange", 24, .1); b.d.cyl((0, 0, .28), (0, 0, .46), .1, "LineWhite", 24, .07); b.d.cyl((0, 0, .46), (0, 0, .72), .07, "Orange", 24, .03); b.finish("Cone")
b = H(); b.cyl((0, 0, 0), (0, 0, .25), .55, "SteelGrey", 32); b.d.loft([[(r * math.cos(a) + o, r * .9 * math.sin(a), z) for a in [i * pi / 16 for i in range(32)]] for z, r, o in ((.2, .34, 0), (.5, .27, 0), (.72, .3, .03), (.86, .46, .1), (1.0, .5, .13), (1.1, .42, .13), (1.14, .2, .12))], Y); [b.bolt((.46 * math.cos(a), .46 * math.sin(a), .25), (0, 0, 1), .05) for a in [i * pi / 4 for i in range(8)]]; b.finish("BollardLite")

os.makedirs(os.path.join(OUT, "models_hero"), exist_ok=True); sc = bpy.context.scene; bounds = {}
for n, me in KIT.items():
    ob = bpy.data.objects.new("SM_" + n, me); sc.collection.objects.link(ob); [o.select_set(False) for o in sc.objects]; ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "models_hero", "SM_%s.fbx" % n), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="OFF", add_leaf_bones=False, bake_anim=False, colors_type="SRGB")
    sc.collection.objects.unlink(ob); co = [v.co for v in me.vertices]; bounds[n] = [[min(c[i] for c in co) for i in range(3)], [max(c[i] for c in co) for i in range(3)]]
json.dump(bounds, open(os.path.join(OUT, "bounds_hero.json"), "w")); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "hero_kit.blend"), compress=True); print("HERO_OK", flush=True)
