"""Port construction kit. Run headless:
blender -b --factory-startup -t 6 --python build_port.py -- <out_dir> [--no-render]
Units: metres. X = along quay, +Y = inland, Z up, sea level = 0, port level = 4.
Writes models/*.fbx, layout.json, previews/*.png, port_kit.blend
"""
import bpy, sys, os, json, math, random
from mathutils import Vector, Matrix, noise

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = argv[0]
RENDER = "--no-render" not in argv
for d in ("models", "previews"):
    os.makedirs(os.path.join(OUT, d), exist_ok=True)
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)

# name: (r, g, b, roughness, metallic) linear colour
MATS = {
    "Fill": (.5, .38, .24, .95, 0), "Terrain": (.10, .17, .05, .95, 0), "Sea": (.012, .075, .10, .12, 0), "Sand": (.50, .37, .21, .95, 0), "WetSand": (.27, .19, .11, .8, 0),
    "Grass": (.10, .17, .05, .95, 0), "Rock": (.20, .19, .18, .9, 0), "Gravel": (.30, .28, .25, .95, 0),
    "Concrete": (.42, .41, .38, .8, 0), "ConcreteDark": (.22, .22, .21, .85, 0), "Asphalt": (.045, .047, .05, .85, 0),
    "LineWhite": (.8, .8, .78, .6, 0), "LineYellow": (.8, .48, .03, .6, 0), "SteelGrey": (.32, .34, .36, .45, .7),
    "Rust": (.25, .09, .035, .85, .2), "CraneBlue": (.035, .11, .21, .4, .1), "CraneRed": (.33, .05, .03, .4, .1),
    "MachineYellow": (.75, .38, .015, .45, .05), "Rubber": (.02, .02, .02, .9, 0), "Glass": (.03, .06, .08, .08, .3),
    "White": (.75, .76, .76, .5, 0), "Cladding": (.46, .52, .57, .5, .3), "RoofBlue": (.06, .17, .29, .5, .2),
    "HullNavy": (.016, .024, .045, .45, 0), "HullRed": (.28, .025, .02, .6, 0), "Orange": (.72, .15, .015, .5, 0),
    "BoxRed": (.24, .038, .025, .55, .1), "BoxBlue": (.022, .075, .17, .55, .1), "BoxGreen": (.035, .13, .085, .55, .1),
    "BoxOrange": (.36, .115, .025, .55, .1), "BoxWhite": (.46, .46, .43, .55, .1), "BoxBrown": (.13, .05, .03, .6, .1), "BoxGrey": (.22, .23, .24, .6, .1), "BoxNavy": (.018, .03, .07, .6, .1), "BoxTeal": (.045, .16, .19, .55, .1),
}
BOX = ["BoxRed", "BoxBlue", "BoxGreen", "BoxOrange", "BoxWhite", "BoxTeal", "BoxBrown", "BoxBrown", "BoxGrey", "BoxNavy", "BoxRed"]
for n, (r, g, b, ro, me) in MATS.items():
    m = bpy.data.materials.new(n)
    m.use_nodes = True
    bs = next((x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED"), None)
    if bs is None:
        bs = m.node_tree.nodes.new("ShaderNodeBsdfPrincipled")
        o = m.node_tree.nodes.new("ShaderNodeOutputMaterial")
        m.node_tree.links.new(bs.outputs[0], o.inputs[0])
    bs.inputs["Base Color"].default_value = (r, g, b, 1)
    bs.inputs["Roughness"].default_value = ro
    bs.inputs["Metallic"].default_value = me
    m.diffuse_color = (r, g, b, 1)

KIT = {}


class B:
    """Accumulates simple solids into one mesh."""
    def __init__(s):
        s.v, s.f, s.m, s.names, s.sm = [], [], [], [], set(); s.c, s.tone = [], None

    def _mat(s, n):
        if n not in s.names:
            s.names.append(n)
        return s.names.index(n)

    def add(s, vs, fs, mat):
        o = len(s.v)
        s.v += [tuple(p) for p in vs]
        s.f += [tuple(o + i for i in f) for f in fs]
        s.m += [s._mat(mat)] * len(fs)
        while len(s.c) < len(s.f) - len(fs): s.c.append((.5, .3))
        s.c += [s.tone or (.35 + .3 * random.random(), random.random() * .6)] * len(fs)

    def box(s, c, d, mat, M=None):
        x, y, z = d[0] / 2, d[1] / 2, d[2] / 2
        vs = [Vector((sx * x, sy * y, sz * z)) for sz in (-1, 1) for sy in (-1, 1) for sx in (-1, 1)]
        if M is not None:
            vs = [M @ p for p in vs]
        vs = [p + Vector(c) for p in vs]
        s.add(vs, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat)

    def beam(s, p, q, w, mat, h=None):
        p, q = Vector(p), Vector(q)
        d = q - p
        M = d.to_track_quat("X", "Z").to_matrix()
        s.box((p + q) / 2, (d.length, w, h or w), mat, M)

    def cyl(s, p, q, r, mat, n=20, r2=None):
        p, q = Vector(p), Vector(q)
        r2 = r if r2 is None else r2
        M = (q - p).to_track_quat("Z", "Y").to_matrix()
        ring = lambda c, rr: [c + M @ Vector((rr * math.cos(2 * math.pi * i / n), rr * math.sin(2 * math.pi * i / n), 0)) for i in range(n)]
        s.add(ring(p, r) + ring(q, r2), [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
              + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], mat)

    def wheel(s, x, y, r, w=.6, mat="Rubber"):
        s.cyl((x, y - w / 2, r), (x, y + w / 2, r), r, mat, 26)
        for k in (-1, 1): s.cyl((x, y + k * (w / 2 - .02), r), (x, y + k * (w / 2 + .05), r), r * .55, "SteelGrey", 16, r * .4)

    def prism(s, outline, z0, z1, mat, scale0=(1, 1)):
        n = len(outline)
        s.add([(x * scale0[0], y * scale0[1], z0) for x, y in outline] + [(x, y, z1) for x, y in outline],
              [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
              + [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))], mat)

    def truss(s, p, q, w, h, mat, step=4, t=.35):
        """Box truss from p to q, width w and height h."""
        p, q = Vector(p), Vector(q)
        d = q - p
        M = d.to_track_quat("X", "Z").to_matrix()
        L, n = d.length, max(1, round(d.length / step))
        P = lambda x, y, z: p + M @ Vector((x, y, z))
        for y in (-w / 2, w / 2):
            for z in (-h / 2, h / 2):
                s.beam(P(0, y, z), P(L, y, z), t, mat)
            for i in range(n):
                a, b = L * i / n, L * (i + 1) / n
                zz = (-h / 2, h / 2) if i % 2 else (h / 2, -h / 2)
                s.beam(P(a, y, zz[0]), P(b, y, zz[1]), t * .6, mat)
        for i in range(n + 1):
            s.beam(P(L * i / n, -w / 2, -h / 2), P(L * i / n, w / 2, -h / 2), t * .6, mat)

    def grid(s, x0, x1, y0, y1, nx, ny, zf, matf):
        o = len(s.v)
        for j in range(ny + 1):
            for i in range(nx + 1):
                x, y = x0 + (x1 - x0) * i / nx, y0 + (y1 - y0) * j / ny
                s.v.append((x, y, zf(x, y)))
        for j in range(ny):
            for i in range(nx):
                a = o + j * (nx + 1) + i
                f = (a, a + 1, a + nx + 2, a + nx + 1)
                s.sm.add(len(s.f)); s.f.append(f)
                s.m.append(s._mat(matf(*(sum(s.v[k][c] for k in f) / 4 for c in range(3)))))

    def loft(s, rings, mat, smooth=True, caps=True):
        n = len(rings[0]); o = len(s.v); s.v += [tuple(p) for rr in rings for p in rr]
        mats = mat if isinstance(mat, (list, tuple)) else [mat] * (len(rings) - 1)
        for k in range(len(rings) - 1):
            for i in range(n):
                if smooth: s.sm.add(len(s.f))
                s.f.append((o + k * n + i, o + k * n + (i + 1) % n, o + (k + 1) * n + (i + 1) % n, o + (k + 1) * n + i)); s.m.append(s._mat(mats[k]))
        if caps:
            s.f.append(tuple(range(o + n - 1, o - 1, -1))); s.m.append(s._mat(mats[0]))
            t = o + (len(rings) - 1) * n; s.f.append(tuple(range(t, t + n))); s.m.append(s._mat(mats[-1]))

    def rail(s, pts, h=1.1, mat="LineYellow", t=.06, step=2.0):
        for p, q in zip(pts, pts[1:]):
            p, q = Vector(p), Vector(q); u = Vector((0, 0, 1))
            for k in (h, h * .5): s.beam(p + u * k, q + u * k, t, mat)
            n = max(1, round((q - p).length / step))
            for i in range(n + 1): c = p.lerp(q, i / n); s.beam(c, c + u * h, t, mat)

    def stair(s, p, q, w=.9, mat="SteelGrey"):
        p, q = Vector(p), Vector(q); d = q - p; side = Vector((-d.y, d.x, 0)); side = side.normalized() * w / 2 if side.length > .01 else Vector((w / 2, 0, 0))
        for k in (-1, 1): s.beam(p + side * k, q + side * k, .12, mat); s.beam(p + side * k + Vector((0, 0, 1)), q + side * k + Vector((0, 0, 1)), .06, "LineYellow")
        n = max(2, round(d.length / .5))
        for i in range(n): c = p.lerp(q, (i + .5) / n); s.beam(c - side, c + side, .22, mat, .05)

    def done(s, name, bevel=.05):
        me = bpy.data.meshes.new(name)
        me.from_pydata(s.v, [], s.f)
        me.polygons.foreach_set("use_smooth", [i in s.sm for i in range(len(s.f))])
        s.c += [(.5, .3)] * (len(s.f) - len(s.c)); ca = me.color_attributes.new("Col", "BYTE_COLOR", "CORNER"); buf = []
        for po in me.polygons: buf += [s.c[po.index][0], s.c[po.index][1], 0, 1] * po.loop_total
        ca.data.foreach_set("color", buf)
        if bevel and not s.sm and len(s.f) < 9000:
            me.polygons.foreach_set("material_index", s.m)
            for n in s.names: me.materials.append(bpy.data.materials[n])
            ob = bpy.data.objects.new("tmp", me); bpy.context.scene.collection.objects.link(ob)
            md = ob.modifiers.new("b", "BEVEL"); md.width = bevel; md.segments = 2; md.limit_method = "ANGLE"; md.angle_limit = math.radians(50); md.use_clamp_overlap = True; md.harden_normals = False
            dg = bpy.context.evaluated_depsgraph_get(); m2 = bpy.data.meshes.new_from_object(ob.evaluated_get(dg), depsgraph=dg); bpy.data.objects.remove(ob); m2.name = name
            m2.polygons.foreach_set("use_smooth", [False] * len(m2.polygons)); me = m2; s.m = [p.material_index for p in me.polygons]; me.materials.clear()
        for n in s.names:
            me.materials.append(bpy.data.materials[n])
        me.polygons.foreach_set("material_index", s.m)
        # box-projected UVs, 1 UV unit = 4 m
        uv = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            nx, ny, nz = map(abs, poly.normal)
            for li in poly.loop_indices:
                x, y, z = me.vertices[me.loops[li].vertex_index].co
                uv.data[li].uv = (x / 4, y / 4) if nz >= nx and nz >= ny else ((y / 4, z / 4) if nx >= ny else (x / 4, z / 4))
        me.validate()
        me.update()
        KIT[name] = me
        return me


def smooth(a, b, t):
    t = max(0, min(1, (t - a) / (b - a)))
    return t * t * (3 - 2 * t)


def nz(x, y, s, seed=0):
    return noise.noise(Vector((x / s, y / s, seed)))


# ---------------------------------------------------------------- ground
def fbm(x, y, s, o=5, seed=0):
    return sum(nz(x, y, s / 2 ** i, seed + i * 7) * .5 ** i for i in range(o))


def ridge(x, y, s, o=4, seed=0):
    return sum((1 - abs(nz(x, y, s / 2 ** i, seed + i * 5)) * 2) * .5 ** i for i in range(o)) / 1.9


def coast_z(x, y):
    ax = abs(x)
    south = 325 + 18 * nz(x, 0, 160, 3) + smooth(900, 3600, ax) * (90 * nz(x, 0, 700, 8) + 40 * nz(x, 0, 230, 9)) + 900 * smooth(2600, 4300, ax) ** 2
    north = 5000 + 260 * nz(x, 7, 900, 11) + 80 * nz(x, 7, 260, 12) - 2100 * smooth(1500, 4300, ax)
    side = 4150 + 220 * nz(9, y, 800, 13) + 70 * nz(9, y, 230, 14)
    d = min(y - south, (north - y) * .8, (side - ax) * .8)                  # distance inside the shoreline
    z = -9 + 12.9 * smooth(-45, 30, d)
    if d < 20: return z
    k = smooth(1100, 2300, ax)                                              # level shelf behind the port, blended out along the coast
    flat = smooth(480, 900, y) * (1 - k) + smooth(120, 620, d) * k
    inner = smooth(60, 1500, min(d, y - 480) * (1 - k) + d * k)
    hills = 16 + 16 * fbm(x, y, 420, 4, 1)
    mount = 330 * inner ** 1.35 * max(0, .25 + .75 * ridge(x + 60 * nz(x, y, 300, 40), y, 1500, 5, 20)) * (.75 + .5 * nz(x, y, 1900, 30))
    return z + max(0, flat * hills * smooth(20, 260, d) + mount) + (1.1 * nz(x, y, 60, 4) * smooth(20, 90, d) if y > 480 or ax > 1100 else 0)


def spaced(lo, hi, c0, c1, fine, coarse):
    v = [lo]
    while v[-1] < hi:
        p = v[-1]; gap = max(0, c0 - p, p - c1); v.append(p + fine + (coarse - fine) * min(1, gap / 1500))
    v[-1] = hi; return v


b = B(); xs, ys = spaced(-4500, 4500, -1300, 1300, 9, 26), spaced(180, 5500, 180, 950, 7, 26)
nxx = len(xs); b.v = [(x, y, coast_z(x, y)) for y in ys for x in xs]; b._mat("Terrain")
for j in range(len(ys) - 1):
    for i in range(nxx - 1):
        q = j * nxx + i; f = (q, q + 1, q + nxx + 1, q + nxx)
        if max(b.v[k][2] for k in f) > -8.9: b.sm.add(len(b.f)); b.f.append(f); b.m.append(0)
b.done("Coast"); print("island faces", len(b.f), flush=True)
b = B(); b.grid(-5000, 5000, -5000, 5000, 40, 40, lambda x, y: 0, lambda *a: "Sea"); b.done("Sea")


def fill2(x, y):
    front = 40 + 230 * smooth(-350, 480, x)          # west is further along
    e = smooth(front - 30, front + 30, y) * smooth(-625, -590, x) * (1 - smooth(560, 615, x))
    return -9 + e * (12.4 + 1.6 * nz(x, y, 28, 5) + 1.0 * nz(x, y, 9, 6))


b = B(); b.grid(-660, 660, 0, 372, 330, 93, fill2, lambda x, y, z: "Fill"); b.done("Fill_Partial")


def pad(x, y):
    e = smooth(22, 42, y) * smooth(-622, -600, x) * (1 - smooth(600, 622, x))
    return -9 + e * 12.9 + (.12 * nz(x, y, 14, 4) if e > .99 else 0)


b = B(); b.grid(-640, 640, 14, 380, 128, 48, pad, lambda x, y, z: "Fill"); b.done("Fill_Full")

b = B(); b.grid(-14, 14, -14, 14, 18, 18, lambda x, y: max(0, 8.5 - .62 * math.hypot(x, y) + .5 * nz(x, y, 4, 9)), lambda *a: "Sand"); b.done("SandPile")

# breakwater: 60 m rubble segment with armour units
b = B(); b.prism([(-31, -7), (31, -7), (31, 7), (-31, 7)], -10, 5, "Rock", (1, 3.2))
for i in range(230):
    x, side = random.uniform(-30, 30), random.choice((-1, 1)); t = random.random()
    q = Matrix.Rotation(random.uniform(0, 3), 3, Vector((random.random(), random.random(), random.random() + .1)).normalized())
    z = 5 - 8 * t; b.box((x, side * (7 + 15.4 * (5 - z) / 15), z), [random.uniform(2, 3.6) for _ in range(3)], random.choice(("Rock", "ConcreteDark", "Rock")), q)
b.done("Breakwater_Rough")
bb = B(); bb.v, bb.f, bb.m, bb.names = list(b.v), list(b.f), list(b.m), list(b.names)
bb.box((0, 0, 5.5), (62, 9, 1), "Concrete"); bb.box((0, 4, 6.7), (62, 1, 1.6), "Concrete"); bb.done("Breakwater_Capped")
b = B(); b.cyl((0, 0, 0), (0, 0, 1), 3, "Concrete", 20); b.cyl((0, 0, 1), (0, 0, 12), 1.7, "White", 20, 1.2)
b.cyl((0, 0, 5), (0, 0, 7.5), 1.62, "CraneRed", 20, 1.5); b.cyl((0, 0, 12), (0, 0, 12.4), 2, "SteelGrey", 20); b.cyl((0, 0, 12.4), (0, 0, 14.2), 1, "Glass", 12); b.cyl((0, 0, 14.2), (0, 0, 15.2), 1.2, "CraneRed", 12, .1); b.done("Beacon")

# ---------------------------------------------------------------- quay, 50 m bays, y 0..40
def piles(b, rows=(3, 12, 21, 30, 38), top=2.4):
    for y in rows:
        for i in range(8):
            b.cyl((-22 + i * 6.28, y, -14), (-22 + i * 6.28, y, top), .55, "SteelGrey" if y < 30 else "Concrete", 8)


b = B(); piles(b); b.done("Quay_Piles")
b = B(); piles(b)
for i in range(8): b.box((-22 + i * 6.28, 20, 2.8), (1.4, 39, 1), "Concrete")
for i in range(8):
    for y in (6, 16, 26, 36): b.beam((-22 + i * 6.28, y, 3.2), (-22 + i * 6.28, y, 5), .12, "Rust")
b.done("Quay_Beams")
b = B(); piles(b); b.box((0, 20, 3.2), (50, 40, 1.6), "Concrete"); b.box((0, .4, 2.2), (50, .8, 2.6), "ConcreteDark"); b.done("Quay_Deck")
b = B(); piles(b); b.box((0, 20, 3.2), (50, 40, 1.6), "Concrete"); b.box((0, .4, 2.2), (50, .8, 2.6), "ConcreteDark")
for y in (5, 35):
    b.box((0, y, 4.08), (50, .25, .16), "SteelGrey"); b.box((0, y, 4.02), (50, 1.4, .05), "ConcreteDark")
b.box((0, 1.9, 4.03), (50, .25, .04), "LineYellow")
def tyre(b, c, R, w):
    n = 28; cx, cy, cz = c; prof = [(R * .56, -w / 2), (R * .8, -w * .56), (R * .97, -w * .42), (R, -w * .2), (R, w * .2), (R * .97, w * .42), (R * .8, w * .56), (R * .56, w / 2), (R * .5, 0)]
    rings = [[(cx + rr * math.cos(2 * math.pi * i / n), cy + yy, cz + rr * math.sin(2 * math.pi * i / n)) for i in range(n)] for rr, yy in prof]; b.loft(rings + [rings[0]], "Rubber", True, False)
for x in (-21.9, -15.6, -9.4, -3.1, 3.1, 9.4, 15.6, 21.9):
    b.box((x, -.12, 1.9), (1.5, .5, 3.6), "Rubber"); tyre(b, (x, -.75, 2.1), 1.15, .75)
    for q in (-.6, .6): b.beam((x + q, .1, 4), (x + q * .8, -.7, 3), .07, "Rust")
b.box((0, .25, 4.14), (50, .4, .28), "ConcreteDark")
for x in (-12.5, 12.5):
    for q in (-.3, .3): b.beam((x + q, -.12, -1), (x + q, -.12, 4.6), .07, "LineYellow")
    [b.beam((x - .3, -.12, -.8 + k * .35), (x + .3, -.12, -.8 + k * .35), .05, "LineYellow") for k in range(14)]
for x in (-20, 0, 20): b.box((x, 20, 4.02), (1.2, 1.2, .05), "SteelGrey"); b.box((x + 6, 12, 4.02), (.5, 6, .05), "SteelGrey")
for k in range(5): b.box((-25 + k * 12.5, 20, 4.005), (.06, 40, .03), "ConcreteDark")
for k in range(-6, 7): b.box((k * 4, 8.6, 4.012), (2.2, .15, .02), "LineWhite")
b.done("Quay_Finished")

# ---------------------------------------------------------------- yard, 50 x 50 tiles
b = B(); b.box((0, 0, .06), (50, 50, .12), "Gravel"); b.done("Tile_Gravel")
b = B()
b.box((0, 0, .05), (50, 50, .1), "Gravel")
for x in (-17, 0, 17): b.box((x, 0, .14), (1.8, 50, .1), "ConcreteDark")
for i in range(5): b.cyl((-22 + i * 2.2, -20, .8), (-22 + i * 2.2, 15, .8), .7, "Concrete", 10)
b.done("Tile_Utilities")
b = B(); b.box((0, 0, .09), (50, 50, .18), "Asphalt"); b.done("Tile_Asphalt")
b = B(); b.box((0, 0, .09), (50, 50, .18), "Asphalt")
for y in (-24, 24): b.box((0, y, .19), (50, .2, .03), "LineWhite")
for i in range(5): b.box((-20 + i * 10, 0, .19), (4, .18, .03), "LineWhite")
b.done("Tile_Road")


def container(b, x, y, z, mat, L=12.2):
    b.tone = (random.random(), random.random() ** 1.6)
    h, w = 2.59, 2.44; c = z + h / 2
    b.box((x, y, c), (L - .12, w - .1, h - .1), mat)
    for sy in (-1, 1):
        for zz in (z + .08, z + h - .06): b.box((x, y + sy * (w / 2 - .05), zz), (L, .1, .14), mat)
        for sx in (-1, 1): b.box((x + sx * (L / 2 - .08), y + sy * (w / 2 - .07), c), (.16, .14, h), mat)
    for sx in (-1, 1):
        for zz in (z + .08, z + h - .06): b.box((x + sx * (L / 2 - .05), y, zz), (.1, w, .14), mat)
        for sy in (-1, 1):
            for zz in (z + .06, z + h - .04): b.box((x + sx * (L / 2 - .08), y + sy * (w / 2 - .08), zz), (.2, .2, .13), "SteelGrey")
    for yy in (-.85, -.35, .35, .85): b.box((x + L / 2, y + yy, c), (.06, .05, h - .35), "SteelGrey")
    b.box((x + L / 2 - .03, y, c), (.05, .05, h - .3), "Rubber")
    for sx in (-1, 1): b.box((x + sx * 2.1, y - .4, z + .1), (.35, w - .7, .12), "Rubber")
    b.box((x - L / 2 + 1.4, y - w / 2 - .005, z + h - .55), (1.5, .02, .35), "White"); b.tone = None


for c in dict.fromkeys(BOX): b = B(); container(b, 0, 0, 0, c); b.done("Container_" + c[3:])
for k, dens in (("A", .85), ("B", .6), ("C", .35)):
    b = B()
    for i in range(10):
        for j in range(6):
            for h in range(4 if random.random() < dens else random.randint(0, 3)):
                container(b, -58.5 + i * 13, -6.75 + j * 2.7, .2 + h * 2.62, random.choice(BOX))
    b.done("ContainerBlock_" + k)

# ---------------------------------------------------------------- ship-to-shore crane: origin on deck, legs at y 5 and 35 -> local 0 and 30
def sts_legs(b, top=41, m="CraneBlue"):
    for y in (0, 30):
        for x in (-9, 9):
            b.box((x, y, 1), (6, 1.6, 1.4), "SteelGrey")
            for k in (-1.8, 0, 1.8): b.cyl((x + k, y - .5, .55), (x + k, y + .5, .55), .5, "SteelGrey", 16)
            b.beam((x, y, 1.6), (x, y, top), 1.5, m)
        b.beam((-9, y, 3.2), (9, y, 3.2), 1.5, m)
        if top > 38: b.beam((-9, y, 38), (9, y, 38), 1.6, m)
    for x in (-9, 9):
        b.beam((x, 0, 15), (x, 30, 15), 1.4, m)
        if top > 38: b.beam((x, 0, 15), (x, 30, 38), .9, m)


b = B(); sts_legs(b, 24); b.done("STS_Stage1")
b = B(); sts_legs(b); b.done("STS_Stage2")
b = B(); sts_legs(b); M_ = "CraneBlue"
for x in (-3.2, 3.2):
    b.truss((x, 46, 41), (x, 0, 41), 1.2, 2.6, M_, 5, .4); b.truss((x, 0, 41), (x, -52, 41), 1.2, 2.6, M_, 5, .4)
for y in (45, 15, -25, -51): b.beam((-3.2, y, 42.4), (3.2, y, 42.4), .6, M_)
for x in (-8, 8):
    b.beam((x, 0, 41), (x * .4, 2, 64), 1.2, M_); b.beam((x, 30, 41), (x * .4, 2, 64), .8, M_)
b.beam((-3.2, 2, 64), (3.2, 2, 64), 1.2, M_)
for x in (-3.2, 3.2):
    for y in (-28, -50): b.beam((x, 2, 64), (x, y, 42.4), .35, "SteelGrey")
    b.beam((x, 2, 64), (x, 44, 42.4), .35, "SteelGrey")

for sx in (-1, 1):                                       # boom walkways, lights
    b.beam((sx * 4.3, 46, 40), (sx * 4.3, -50, 40), 1, "SteelGrey", .1); b.rail([(sx * 4.75, 46, 40), (sx * 4.75, -50, 40)])
    for y in range(-46, 45, 12): b.box((sx * 4.4, y, 39.6), (.6, .5, .3), "White")
for k in range(9):                                       # zig-zag stair tower on the landside leg
    z0 = 2 + k * 4.2; x0, x1 = (10.6, 14.6) if k % 2 else (14.6, 10.6); b.stair((x0, 30, z0), (x1, 30, z0 + 4.2)); b.box((x1, 30, z0 + 4.2), (1.6, 1.8, .1), "SteelGrey"); b.beam((9, 30, z0 + 4), (15.4, 30, z0 + 4), .2, M_)
b.beam((15.5, 30, 1), (15.5, 30, 40), .3, M_)
for x in (-9, 9):
    b.beam((x, 0, 15.9), (x, 30, 15.9), 1.5, "SteelGrey", .1); b.rail([(x - .8, 0, 16), (x - .8, 30, 16)]); b.rail([(x + .8, 0, 16), (x + .8, 30, 16)])
    b.beam((x, 30, 17), (x, 8, 38), .8, M_)
b.cyl((-11, 32, 6), (-10, 32, 6), 3, "MachineYellow", 32); b.cyl((-11.1, 32, 6), (-9.9, 32, 6), 1.1, "SteelGrey"); b.box((-9, 32.2, 3), (3, 1.6, 3), "White")
b.rail([(-4.5, 29.4, 48.4), (4.5, 29.4, 48.4), (4.5, 42.6, 48.4), (-4.5, 42.6, 48.4), (-4.5, 29.4, 48.4)]); b.rail([(-3.2, 1, 64.6), (3.2, 1, 64.6), (3.2, 3, 64.6), (-3.2, 3, 64.6), (-3.2, 1, 64.6)])
for x in (-2.4, 0, 2.4): b.box((x, 29.4, 45.6), (1.4, .1, 1.6), "SteelGrey")
b.box((0, 36, 45.5), (9, 13, 5), "White"); b.box((0, 36, 48.2), (9.6, 13.6, .4), "RoofBlue"); b.done("STS_Frame")


def spreader(b, drop, load=None):
    b.box((0, 0, -1), (6, 5, 1.2), "SteelGrey"); b.box((2.6, -4, -3.2), (2.2, 2.6, 2.6), "Glass"); b.box((2.6, -4, -1.8), (2.4, 2.8, .3), "White")
    for x in (-2.5, 2.5):
        for y in (-1, 1): b.beam((x, y, -1.5), (x, y, -drop), .12, "Rubber")
    b.box((0, 0, -drop - .3), (12.2, 1.2, .6), "LineYellow")
    for x in (-6, 6): b.box((x, 0, -drop - .4), (.5, 2.5, .6), "LineYellow")
    if load: container(b, 0, 0, -drop - .7 - 2.6, load)


b = B(); spreader(b, 20, "BoxOrange"); b.done("STS_Trolley")
# rubber-tyred gantry, spans y -13..13
b = B()
for x in (-5, 5):
    for y in (-13, 13): b.beam((x, y, 1.6), (x, y, 19), .9, "CraneRed"); [b.wheel(x + k, y, .8) for k in (-1, 1)]
for y in (-13, 13): b.beam((-6.5, y, 2), (6.5, y, 2), 1, "CraneRed"); b.beam((-5, y, 18), (5, y, 18), .6, "CraneRed")
for x in (-3.5, 3.5): b.beam((x, -14, 19.6), (x, 14, 19.6), 1.1, "CraneRed", 1.6)
b.box((0, 14.2, 4), (6, 1.6, 2.6), "White")
for sx in (-1, 1): b.beam((sx * 4.7, -14, 20.4), (sx * 4.7, 14, 20.4), .9, "SteelGrey", .1); b.rail([(sx * 5.1, -14, 20.4), (sx * 5.1, 14, 20.4)])
for k in range(4): z0 = 2.5 + k * 4.4; y0, y1 = (14.2, 14.2); b.stair((-5.6 if k % 2 else 5.6, 14.3, z0 + 3), (5.6 if k % 2 else -5.6, 14.3, z0 + 5.6))
[b.box((x, y, 18.4), (.7, .5, .35), "White") for x in (-3, 3) for y in (-10, -4, 4, 10)]; b.beam((-5, -13, 9), (5, -13, 9), .4, "CraneRed"); b.done("RTG_Frame")
b = B(); spreader(b, 5, "BoxTeal"); b.done("RTG_Trolley")

# ---------------------------------------------------------------- construction plant (forward = +X)
def tracks(b, L=6, w=1, gap=3.6, h=1.3):
    for y in (-gap / 2, gap / 2):
        b.box((0, y, h / 2), (L - h, w, h), "Rubber"); [b.cyl((x, y - w / 2, h / 2), (x, y + w / 2, h / 2), h / 2, "Rubber", 12) for x in (-(L - h) / 2, (L - h) / 2)]


def cab(b, x, y, z, w=1.8): b.box((x, y, z + 1.1), (w, 1.7, 2.2), "Glass"); b.box((x, y, z + 2.3), (w + .2, 1.9, .2), "MachineYellow"); b.box((x, y, z + .2), (w + .1, 1.8, .4), "MachineYellow")


b = B(); tracks(b, 9, 1.4, 6, 1.6); b.box((0, 0, 1.3), (4, 6, .9), "ConcreteDark"); b.done("CrawlerCrane_Base")
b = B(); b.box((-2.5, 0, 1.5), (9, 3.6, 2.2), "MachineYellow"); b.box((-6.8, 0, 1.6), (1.8, 5, 2.8), "ConcreteDark"); cab(b, 2.2, 2.4, .5)
b.truss((2, 0, 1.5), (24, 0, 46), 1.8, 1.8, "CraneRed", 3, .22); b.beam((-5, 0, 2.5), (-3, 0, 11), .5, "CraneRed"); b.beam((-3, 0, 11), (24, 0, 46), .14, "Rubber")
b.beam((24, 0, 46), (24, 0, 14), .12, "Rubber"); b.box((24, 0, 13.4), (.9, .9, 1.4), "LineYellow"); b.box((24, 0, 9.5), (9, .6, .8), "SteelGrey")
for x in (20, 28): b.beam((24, 0, 12.8), (x, 0, 9.9), .08, "Rubber")
b.done("CrawlerCrane_Upper")
b = B(); tracks(b, 8, 1.2, 5, 1.5); b.box((-1.5, 0, 2.9), (7, 3.6, 2.4), "MachineYellow"); cab(b, 2, 2.2, 1.9)
b.truss((5, 0, 1), (5, 0, 34), 1.2, 1.2, "MachineYellow", 3, .22); b.beam((-3, 0, 4), (4.6, 0, 24), .4, "SteelGrey"); b.cyl((6.6, 0, -4), (6.6, 0, 23), .55, "SteelGrey", 12); b.done("PilingRig")
b = B(); b.box((0, 0, 0), (1.8, 1.6, 6), "Orange"); b.done("PilingRig_Hammer")
b = B(); tracks(b, 5, .8, 2.8, 1.1); b.done("Excavator_Base")
b = B(); b.box((-.8, 0, .9), (4, 2.7, 1.5), "MachineYellow"); cab(b, .9, .8, .2, 1.6); b.beam((1, -.5, 1), (4.6, -.5, 5), .55, "MachineYellow"); b.beam((4.6, -.5, 5), (7.4, -.5, 1.6), .42, "MachineYellow"); b.box((7.2, -.5, .9), (1.3, 1.5, 1.2), "ConcreteDark"); b.done("Excavator_Upper")
b = B(); tracks(b, 4.6, .8, 2.6, 1.3); b.box((.3, 0, 1.7), (3.6, 1.7, 1.4), "MachineYellow"); cab(b, -.9, 0, 1.8); b.box((3.2, 0, .9), (.35, 4.2, 1.6), "SteelGrey")
[b.beam((1, y, .8), (3.2, y, .7), .25, "MachineYellow") for y in (-1.6, 1.6)]; b.done("Bulldozer")
b = B(); [b.wheel(x, y, .95, .8) for x in (2.6, -1.4, -3.2) for y in (-1.3, 1.3)]; b.box((-.3, 0, 1.4), (8, 1.4, .6), "ConcreteDark"); cab(b, 3, 0, 1.4, 1.9)
b.box((-1.7, 0, 2.1), (5.6, 2.8, .3), "MachineYellow"); [b.box((-1.7, y, 2.9), (5.6, .2, 1.5), "MachineYellow") for y in (-1.35, 1.35)]; b.box((1, 0, 3), (.2, 2.8, 1.8), "MachineYellow"); b.box((-1.7, 0, 3), (5, 2.4, 1.4), "Sand"); b.done("DumpTruck")
b = B(); [b.wheel(x, y, .9, .8) for x in (2.8, -1.2, -2.8) for y in (-1.2, 1.2)]; b.box((0, 0, 1.3), (8, 1.3, .5), "ConcreteDark"); cab(b, 3, 0, 1.2, 1.7)
b.cyl((-3.4, 0, 2.6), (.2, 0, 3.1), 1.3, "White", 14, 1.5); b.cyl((.2, 0, 3.1), (1.7, 0, 3.2), 1.5, "Orange", 14, .8); b.done("ConcreteMixer")
b = B(); b.cyl((2, -1.1, .9), (2, 1.1, .9), .9, "SteelGrey", 18); [b.wheel(-1.5, y, .8) for y in (-.8, .8)]; b.box((-.8, 0, 1.6), (3, 1.7, 1.2), "MachineYellow"); cab(b, -.2, 0, 2); b.done("RoadRoller")
# tower crane
b = B(); b.box((0, 0, .5), (6, 6, 1), "Concrete"); b.truss((0, 0, 1), (0, 0, 45), 2, 2, "MachineYellow", 3, .28); b.done("TowerCrane_Mast")
b = B(); b.box((0, 0, .5), (2.6, 2.6, 1.2), "SteelGrey"); b.truss((1, 0, 2), (46, 0, 2), 1.5, 1.6, "MachineYellow", 3, .22); b.truss((-14, 0, 2), (-1, 0, 2), 1.5, 1.4, "MachineYellow", 3, .22)
b.beam((0, 0, 1), (0, 0, 10), .8, "MachineYellow"); b.beam((0, 0, 10), (32, 0, 3), .12, "Rubber"); b.beam((0, 0, 10), (-12, 0, 3), .12, "Rubber"); b.box((-12, 0, .8), (3, 2, 2.8), "ConcreteDark"); cab(b, 1.6, 1.8, -.8, 1.6)
b.beam((30, 0, 1), (30, 0, -20), .1, "Rubber"); b.box((30, 0, -20.5), (.7, .7, 1), "LineYellow"); b.box((30, 0, -22.6), (6, 1.6, .5), "SteelGrey"); b.done("TowerCrane_Jib")

# ---------------------------------------------------------------- road and rail (forward = +X)
for c in ("Red", "Blue", "White"):
    b = B(); [b.wheel(x, y, .52, .5) for x in (6.6, 3.2, 2, -5.2, -6.4) for y in (-1, 1)]; b.box((0, 0, 1.05), (14, 1, .35), "ConcreteDark")
    b.box((6.6, 0, 2.1), (2.2, 2.4, 2.3), "White"); b.box((7.5, 0, 2.6), (.5, 2.2, .9), "Glass"); container(b, -1, 0, 1.25, "Box" + c); b.done("ContainerTruck_" + c)
b = B(); b.box((0, 0, .15), (50, 3.4, .3), "Gravel"); [b.box((-24.4 + i * 1.25, 0, .36), (.3, 2.6, .16), "ConcreteDark") for i in range(40)]; [b.box((0, y, .52), (50, .09, .17), "SteelGrey") for y in (-.75, .75)]; b.done("RailTrack")
b = B(); [b.wheel(x, y, .5, .2, "SteelGrey") for x in (-7, -5, 5, 7) for y in (-.75, .75)]; b.box((0, 0, 1.3), (19, 2.8, .7), "ConcreteDark"); b.box((-1.5, 0, 2.8), (14, 2.2, 2.4), "CraneRed"); b.box((7, 0, 3), (3.4, 2.8, 2.9), "LineYellow"); b.box((8.5, 0, 3.6), (.6, 2.4, 1), "Glass"); b.done("Locomotive")
for i, (p, q) in enumerate((("BoxBlue", "BoxRed"), ("BoxGreen", "BoxOrange"), ("BoxWhite", "BoxTeal"))):
    b = B(); [b.wheel(x, y, .45, .2, "SteelGrey") for x in (-10.5, -9, 9, 10.5) for y in (-.75, .75)]; b.box((0, 0, 1.1), (25.6, 2.4, .4), "ConcreteDark"); container(b, -6.3, 0, 1.3, p); container(b, 6.3, 0, 1.3, q); b.done("RailWagon_%d" % (i + 1))

# ---------------------------------------------------------------- vessels (bow = +X, waterline z = 0)
def hull(b, L, W, dr, fb, mat, low="HullRed", n=44):
    """Lofted ship hull: rounded bilge, raked flared bow, sheer line, bulwark."""
    def sec(t, flare, xb, xs):
        half = []
        for i in range(n + 1):
            u = i / n; x = -L / 2 * xs + u * (L * xb / 2 + L / 2 * xs)
            fwd = max(0, (u - .72) / .28); aft = max(0, (.14 - u) / .14)
            wy = W / 2 * t * (1 - fwd ** (1.7 + flare)) * (1 - .3 * aft ** 2 * (1.6 - flare)); half.append((x, max(wy, .02)))
        return half
    lv = [(-dr, .62, 0, .90, .93, low), (-dr * .85, .86, .1, .935, .96, low), (-dr * .5, .97, .25, .955, .985, low), (0, 1, .5, .965, 1, low), (.35, 1, .55, .967, 1, "White"), (fb * .5, 1, .9, .985, 1, mat), (fb, 1, 1.4, 1.0, 1, mat)]
    rings = []
    for z, t, fl, xb, xs, _ in lv:
        hf = sec(t, fl, xb, xs); sh = lambda x: (z / fb * fb * .16 * max(0, x / (L / 2) - .45) ** 1.5 if z > 0 else 0)
        rings.append([(x, -y, z + sh(x)) for x, y in hf] + [(x, y, z + sh(x)) for x, y in reversed(hf)])
    b.loft(rings, [l[5] for l in lv[1:]]); top = rings[-1]; m = len(top)
    for i in range(m):
        p, q = Vector(top[i]), Vector(top[(i + 1) % m])
        if (q - p).length > .3: b.beam(p + Vector((0, 0, .35)), q + Vector((0, 0, .35)), max(.12, W * .008), mat, max(.7, fb * .09))


b = B(); hull(b, 290, 38, 9, 13, "HullNavy")
b.box((-85, 0, 25), (14, 34, 24), "White"); b.box((-78.8, 0, 34), (2, 38, 3), "Glass"); b.box((-85, 0, 37.5), (12, 40, 1.4), "White"); b.beam((-86, 0, 38), (-86, 0, 48), .8, "White"); b.box((-108, 0, 24), (9, 11, 22), "CraneBlue"); [b.cyl((-108 + dx, dy, 35), (-108 + dx, dy, 39), .7, "Rubber") for dx in (-2, 2) for dy in (-2, 2)]
for f in range(6):
    b.box((-85, 0, 16 + f * 3.4), (14.5, 34.6, .25), "SteelGrey"); b.rail([(-77.8, -17, 16.1 + f * 3.4), (-77.8, 17, 16.1 + f * 3.4)], t=.08)
    for y in range(-15, 16, 3): b.box((-77.95, y, 17.9 + f * 3.4), (.12, 1.3, 1), "Glass")
    for sy in (-1, 1):
        for x in range(-90, -79, 3): b.box((x, sy * 17.05, 17.9 + f * 3.4), (1.2, .12, 1), "Glass")
for sy in (-1, 1): b.cyl((-97, sy * 16, 20), (-91, sy * 16, 20), 1.5, "Orange"); b.beam((-98, sy * 16, 14), (-98, sy * 16, 23), .3, "White"); b.beam((-90, sy * 16, 14), (-90, sy * 16, 23), .3, "White")
b.beam((-86, -5, 44), (-86, 5, 44), .3, "White"); b.beam((-86, 0, 46), (-83, 0, 46), .8, "White", .3); b.beam((128, 0, 14), (128, 0, 27), .7, "White"); b.box((124, 0, 15), (8, 5, 1.6), "CraneRed")
for i in range(17):
    x = 124.7 - i * 13.4
    if -118 < x < -72: continue
    w = 13 if x > 100 else 17.5; [b.beam((x, yy, 13), (x, yy, 21), .3, "CraneRed") for yy in (-w, -w / 2, 0, w / 2, w)]; b.beam((x, -w, 21), (x, w, 21), .7, "SteelGrey", .15); b.rail([(x, -w, 21), (x, w, 21)], t=.07, step=4)
for i in range(18):
    x = 118 - i * 13.4
    if not (-118 < x < -75): b.box((x, 0, 13.6), (12.7, 24 if x > 100 else 35, 1.1), "Rust")
for i in range(18):
    x = 118 - i * 13.4
    if x < -75 and x > -118: continue
    w = 5 if x > 100 else 7
    for j in range(-w + 1, w):
        for h in range(max(2, int(5.6 - max(0, x - 70) / 22 + random.uniform(-1.2, 1)))): container(b, x, j * 2.6, 14.2 + h * 2.62, random.choice(BOX))
b.done("ContainerShip")
b = B(); hull(b, 95, 20, 5, 5, "Orange"); b.box((-34, 0, 11), (15, 16, 12), "White"); b.box((-26.4, 0, 14.5), (.6, 15, 2), "Glass"); b.box((6, 0, 5.4), (46, 14, .9), "WetSand"); [b.box((6, y, 6), (48, .6, 2.4), "SteelGrey") for y in (-7.4, 7.4)]
b.beam((-20, 11.4, 6), (24, 13, -8), 1.4, "Rust"); b.beam((24, 9, 4), (24, 13, 12), .8, "MachineYellow"); b.beam((-18, 9, 4), (-18, 13, 12), .8, "MachineYellow"); b.beam((40, 0, 5), (54, 0, 12), 1.2, "Rust"); b.done("Dredger")
b = B(); hull(b, 16, 5, 1.2, 1.8, "White", "HullNavy"); b.box((-1, 0, 3), (6, 3.6, 2.4), "White"); b.box((1.2, 0, 3.4), (2, 3.7, 1.1), "Glass"); b.beam((-1, 0, 4), (-1, 0, 8), .2, "Orange"); b.done("SurveyBoat")
b = B(); hull(b, 30, 10, 3, 3, "CraneRed", "HullNavy"); b.box((2, 0, 5.5), (9, 6.5, 5), "White"); b.box((3, 0, 9), (5, 5, 2.4), "Glass"); b.beam((1, 0, 10), (1, 0, 16), .4, "White"); b.cyl((-3, 0, 7), (-3, 0, 11), .9, "LineYellow", 10); b.done("Tug")
b = B(); b.box((0, 0, .2), (60, 20, 4.4), "Rust"); b.grid(-26, 26, -8.5, 8.5, 26, 9, lambda x, y: 2.4 + max(0, 3 - abs(y) * .33 + .8 * nz(x, y, 5, 1)) * min(1, (26 - abs(x)) / 6), lambda *a: "Rock"); b.done("RockBarge")
b = B(); b.cyl((0, 0, -.6), (0, 0, .8), 1.3, "LineYellow", 14); b.beam((0, 0, .8), (0, 0, 4), .4, "LineYellow"); b.box((0, 0, 4.3), (.6, .6, .6), "CraneRed"); b.done("Buoy")

# ---------------------------------------------------------------- buildings
def shed(b, stage, L=90, W=42, H=12):
    b.box((0, 0, .2), (L + 2, W + 2, .4), "Concrete"); n = 9
    for i in range(n + 1):
        x = -L / 2 + L * i / n
        for y in (-W / 2, W / 2): b.beam((x, y, .4), (x, y, H), .5, "SteelGrey")
        for s in (-1, 1): b.beam((x, s * W / 2, H), (x, 0, H + 4), .5, "SteelGrey")
    for y, z in ((-W / 2, H), (W / 2, H), (0, H + 4)): b.beam((-L / 2, y, z), (L / 2, y, z), .35, "SteelGrey")
    if stage < 2: return
    a, e = (-L / 2, L / 2) if stage == 3 else (-L / 2, L * .1); sl = math.atan2(4, W / 2)
    for s in (-1, 1):
        b.box(((a + e) / 2, s * W / 4, H + 2.35), (e - a + .6, math.hypot(W / 2, 4) + 1, .25), "RoofBlue", Matrix.Rotation(-s * sl, 3, "X"))
        b.box(((a + e) / 2, s * W / 2, H / 2 + .4), (e - a, .3, H - .4), "Cladding")
    b.box((-L / 2, 0, H / 2 + .4), (.3, W, H), "Cladding")
    for gx in ((-L / 2,) if stage == 2 else (-L / 2, L / 2)): b.add([(gx + dx, y, z) for dx in (-.15, .15) for y, z in ((-W / 2, H), (W / 2, H), (0, H + 4))], [(0, 2, 1), (3, 4, 5), (0, 1, 4, 3), (1, 2, 5, 4), (2, 0, 3, 5)], "Cladding")
    if stage == 3:
        b.box((L / 2, 0, H / 2 + .4), (.3, W, H), "Cladding")
        for i in range(1, n): b.box((-L / 2 + L * i / n, 0, H + 4.9), (2.2, 2.2, 1.6), "SteelGrey"); b.cyl((-L / 2 + L * i / n, 0, H + 5.6), (-L / 2 + L * i / n, 0, H + 6.3), .9, "White")
        for sy in (-1, 1): b.box((0, sy * (W / 2 + .35), H + .15), (L + .8, .35, .3), "White"); [b.cyl((-L / 2 + 5 + k * 20, sy * (W / 2 + .3), .4), (-L / 2 + 5 + k * 20, sy * (W / 2 + .3), H), .12, "White", 8) for k in range(5)]; b.box((0, sy * (W / 2 + .2), H - 1.6), (L - 4, .15, 1.2), "Glass")
        for sx in (-1, 1): b.box((sx * (L / 2 + .2), 0, 3.4), (.2, 7, 6), "White"); b.box((sx * (L / 2 + .25), 12, 1.6), (.2, 1.2, 2.4), "SteelGrey")
        for i in range(8): b.box((-L / 2 + 8 + i * 10.5 - 3.4, -W / 2 - 1.6, .9), (.4, .4, 1.2), "LineYellow"); b.box((-L / 2 + 8 + i * 10.5, -W / 2 - .55, .8), (5.4, .7, .8), "Rubber")
        for i in range(8): b.box((-L / 2 + 8 + i * 10.5, -W / 2 - .2, 3), (5, .3, 5.2), "White"); b.box((-L / 2 + 8 + i * 10.5, -W / 2 - 1.4, 6.2), (6, 2.6, .25), "RoofBlue")


for s in (1, 2, 3): b = B(); shed(b, s); b.done("Warehouse_Stage%d" % s)


def office(b, stage, L=36, W=20, F=8, fh=4):
    fl = {1: 4, 2: 8, 3: 8}[stage]; b.box((0, 0, .25), (L + 4, W + 4, .5), "Concrete")
    for f in range(fl + 1): b.box((0, 0, .5 + f * fh), (L, W, .4), "Concrete")
    for f in range(fl):
        for i in range(6):
            for y in (-W / 2 + 1, 0, W / 2 - 1): b.box((-L / 2 + 1 + i * (L - 2) / 5, y, .5 + f * fh + fh / 2), (.6, .6, fh), "Concrete")
    for f in range({1: 0, 2: 4, 3: 8}[stage]):
        for i in range(19): [b.box((-L / 2 + L * i / 18, sy * (W / 2 + .28), .7 + f * fh + 2.2), (.12, .2, 2.5), "SteelGrey") for sy in (-1, 1)]
        for i in range(11): [b.box((sx * (L / 2 + .28), -W / 2 + W * i / 10, .7 + f * fh + 2.2), (.2, .12, 2.5), "SteelGrey") for sx in (-1, 1)]
        b.box((0, 0, .7 + f * fh + 2.2), (L + .4, W + .4, 2.5), "Glass"); b.box((0, 0, .7 + f * fh + .4), (L + .6, W + .6, 1.1), "White")
    if stage == 2:                                       # scaffold on the open floors
        for sy in (-1, 1):
            for i in range(13): b.cyl((-L / 2 + i * 3, sy * (W / 2 + 1.8), .5), (-L / 2 + i * 3, sy * (W / 2 + 1.8), 34), .06, "Orange", 6)
            for k in range(16): b.beam((-L / 2, sy * (W / 2 + 1.8), 2.5 + k * 2), (L / 2, sy * (W / 2 + 1.8), 2.5 + k * 2), .06, "Orange"); b.beam((-L / 2, sy * (W / 2 + 1.2), 2.4 + k * 2), (L / 2, sy * (W / 2 + 1.2), 2.4 + k * 2), 1, "Sand", .05)
    if stage == 3:
        for x, y in ((-12, -4), (-6, 5), (-13, 5), (0, -6)): b.box((x, y, 35), (3.4, 2.6, 2.2), "SteelGrey"); b.cyl((x, y, 36), (x, y, 36.5), 1, "Rubber")
        b.rail([(-L / 2, -W / 2, 33.9), (L / 2, -W / 2, 33.9), (L / 2, W / 2, 33.9), (-L / 2, W / 2, 33.9), (-L / 2, -W / 2, 33.9)]); b.box((0, -W / 2 - 3, 4.2), (12, 6, .4), "White"); [b.cyl((x, -W / 2 - 5.4, .5), (x, -W / 2 - 5.4, 4), .2, "White") for x in (-5, 5)]
        b.box((0, 0, 33.4), (L + 1, W + 1, 1), "White"); b.cyl((8, 0, 33), (8, 0, 44), 3, "White", 16); b.cyl((8, 0, 44), (8, 0, 48), 5, "Glass", 16, 6); b.cyl((8, 0, 48), (8, 0, 49), 6.6, "RoofBlue", 16); b.beam((8, 0, 49), (8, 0, 58), .4, "CraneRed")
    elif stage == 1:
        for i in range(6): b.beam((-L / 2 + 1 + i * (L - 2) / 5, 0, 16), (-L / 2 + 1 + i * (L - 2) / 5, 0, 19), .15, "Rust")


for s in (1, 2, 3): b = B(); office(b, s); b.done("Operations_Stage%d" % s)
b = B()
for x in (-24, -8, 8, 24):
    for y in (-6, 6): b.beam((x, y, 0), (x, y, 8), .7, "SteelGrey")
for y in (-6, 6): b.beam((-26, y, 8), (26, y, 8), .7, "SteelGrey")
gate_n = (len(b.v), len(b.f)); b.done("Gate_Frame")
b.box((0, 0, 9), (56, 17, 1.4), "White"); b.box((0, -8.6, 9), (56, .2, 1), "CraneBlue")
for x in (-16, 0, 16): b.box((x, 0, 1.6), (2.4, 5, 3), "Glass"); b.box((x, 0, .15), (3.4, 12, .3), "Concrete"); b.beam((x + 1.5, -4, 1.2), (x + 7, -4, 1.2), .15, "CraneRed")
b.done("Gate_Finished")
b = B(); b.cyl((0, 0, 0), (0, 0, 32), .5, "SteelGrey", 10, .25); b.cyl((0, 0, 31), (0, 0, 31.5), 2, "SteelGrey", 12); [b.box((2 * math.cos(a), 2 * math.sin(a), 30.7), (.9, .9, .5), "White") for a in [k * math.pi / 4 for k in range(8)]]; b.done("LightMast")
b = B(); [b.box((x, y, 1.45 + z), (6, 2.5, 2.7), random.choice(("White", "BoxBlue"))) for x in (-13, -6.5, 0, 6.5, 13) for z in (0, 2.8) for y in (0,)]; [b.box((x, -1.28, 1.8 + z), (2.6, .05, 1), "Glass") for x in (-13, -6.5, 0, 6.5, 13) for z in (0, 2.8)]; b.done("SiteOffices")
b = B(); [b.cyl((-6, -3 + i * 1.3 + (l % 2) * .65, .6 + l * 1.1), (24, -3 + i * 1.3 + (l % 2) * .65, .6 + l * 1.1), .55, "SteelGrey", 10) for l in range(3) for i in range(6 - l)]; b.done("PileStack")
b = B(); b.cyl((0, 0, 0), (0, 0, 2.2), .05, "Orange", 6); b.box((.35, 0, 2), (.7, .04, .45), "CraneRed"); b.cyl((0, 0, 0), (0, 0, .3), .35, "White", 8); b.done("SurveyMarker")

b = B()
for i in range(21): b.cyl((-25 + i * 2.5, 0, 0), (-25 + i * 2.5, 0, 2.6), .05, "SteelGrey", 6)
for z in (.2, 1.0, 1.8, 2.5): b.beam((-25, 0, z), (25, 0, z), .03, "SteelGrey")
[b.beam((-25 + i * .5, 0, .2), (-25 + i * .5, 0, 2.5), .018, "SteelGrey") for i in range(100)]; b.done("Fence", 0)
b = B(); [b.prism([(-1.45 + i * 3, -.3), (1.45 + i * 3, -.3), (1.45 + i * 3, .3), (-1.45 + i * 3, .3)], 0, .9, "Orange" if i % 2 else "White", (1, 1)) for i in range(-4, 5)]; b.done("Barriers")
b = B()
for i in range(3):
    for k in range(4): [b.cyl((-6, i * 3 + j * .12 - .6, .2 + k * .12), (6, i * 3 + j * .12 - .6, .2 + k * .12), .05, "Rust", 6) for j in range(10)]
for i in range(4): b.box((10, i * 1.8, .7), (4, 1.4, 1.4), "Concrete"); b.box((15, i * 1.8, .5), (2.4, 1.4, 1), "BoxOrange")
b.done("MaterialStacks", 0)
for t, (L, W, F, roof) in enumerate(((11, 9, 1, "BoxRed"), (13, 10, 2, "Rust"), (18, 12, 3, "RoofBlue"), (26, 16, 5, None))):
    b = B(); H = F * 3.2; b.box((0, 0, H / 2), (L, W, H), "White" if t % 2 == 0 else "Concrete")
    for f in range(F):
        for i in range(int(L // 3)): [b.box((-L / 2 + 1.6 + i * 3, sy * W / 2, 1.7 + f * 3.2), (1.3, .16, 1.4), "Glass") for sy in (-1, 1)]
        for i in range(int(W // 3)): [b.box((sx * L / 2, -W / 2 + 1.6 + i * 3, 1.7 + f * 3.2), (.16, 1.3, 1.4), "Glass") for sx in (-1, 1)]
    if roof: b.add([(-L / 2 - .7, -W / 2 - .7, H), (L / 2 + .7, -W / 2 - .7, H), (L / 2 + .7, W / 2 + .7, H), (-L / 2 - .7, W / 2 + .7, H), (-L / 2 + W * .3, 0, H + W * .33), (L / 2 - W * .3, 0, H + W * .33)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4), (3, 2, 1, 0)], roof)
    else: b.box((0, 0, H + .4), (L + .5, W + .5, .8), "White"); b.box((3, 0, H + 1.6), (4, 4, 2), "SteelGrey")
    b.done("House_%d" % (t + 1))


b = B()
for i in range(3):
    for k in range(3 - i): b.cyl((-3, k * 1.25 + i * .62, .6 + i * 1.05), (3, k * 1.25 + i * .62, .6 + i * 1.05), .6, "ConcreteDark", 28)
for i in range(6): b.box((6 + (i % 2) * 1.5, (i // 2) * 1.5, .55), (1.2, 1.2, 1.1), "BoxWhite")
for i in range(9): b.cyl((10 + (i % 3) * .8, (i // 3) * .8, 0), (10 + (i % 3) * .8, (i // 3) * .8, .95), .3, random.choice(("BoxBlue", "BoxRed", "Rust")), 24)
b.done("YardClutter")
b = B(); b.box((0, 0, .7), (2.6, 1.5, .8), "LineYellow"); b.wheel(-.4, -.8, .35, .25); b.wheel(-.4, .8, .35, .25); b.cyl((.4, 0, 1), (.4, 0, 8.5), .09, "SteelGrey", 12); b.box((.4, 0, 8.6), (.2, 2.2, .15), "SteelGrey")
[b.box((.55, y, 8.7), (.3, .5, .45), "White") for y in (-.9, -.3, .3, .9)]; b.beam((-1.3, 0, .6), (-2.3, 0, .4), .1, "SteelGrey"); b.done("LightTower")
for nme, dim in (("Bollard", .5), ("SupportShip", 5)): b = B(); b.box((0, 0, dim), (dim, dim, dim), "LineYellow"); b.done(nme)   # stand-ins for generated models


def ribbon(name, pts, w, mat, lift):
    b = B(); ring = []
    fine = [Vector(p).lerp(Vector(q), k / 12) for p, q in zip(pts, pts[1:]) for k in range(12)] + [Vector(pts[-1])]
    for i, p in enumerate(fine):
        d = (fine[min(i + 1, len(fine) - 1)] - fine[max(i - 1, 0)]).normalized(); n = Vector((-d.y, d.x))
        for k in (-1, 0, 1): q = p + n * k * w / 2; b.v.append((q.x, q.y, max(coast_z(*(p + n * w * .5)), coast_z(*(p - n * w * .5)), coast_z(p.x, p.y)) + lift))
    for i in range(len(fine) - 1):
        for k in range(2): a = i * 3 + k; b.sm.add(len(b.f)); b.f.append((a + 1, a, a + 3, a + 4)); b.m.append(b._mat(mat))
    b.done(name)


ribbon("Highway", [(930, 470), (1100, 470), (1300, 480), (1500, 505), (1750, 540), (2050, 560), (2400, 640), (2800, 800), (3150, 1050)], 14, "Asphalt", .5)
ribbon("TownRoad", [(1180, 474), (1185, 560), (1210, 650), (1290, 720), (1420, 760), (1580, 770), (1720, 730), (1800, 640), (1810, 545)], 8, "Asphalt", .5)

# ================================================================ layout
ITEMS = []
ALL = [1, 2, 3, 4, 5, 6]


def P(asset, x, y, z, yaw=0, phases=ALL, area="overview", motion=None, parent=None, scale=1):
    assert asset in KIT, asset
    ITEMS.append(dict(id="%s_%03d" % (asset, len(ITEMS)), asset=asset, loc=[round(v, 3) for v in (x, y, z)], yaw=yaw, scale=scale, phases=phases, area=area, motion=motion, parent=parent))
    return ITEMS[-1]["id"]


def path(pts, period, loop=True): return dict(type="path", pts=[list(p) for p in pts], period=period, closed=loop)
def swing(a, period): return dict(type="yaw", amp=a, period=period)
def slide(axis, d, period, phase=0): return dict(type="slide", axis=axis, dist=d, period=period, offset=phase)


Z = 4.0
P("Sea", 0, 0, 0); P("Coast", 0, 0, 0); P("Highway", 0, 0, 0); P("TownRoad", 0, 0, 0)
rs = random.Random(3); town = []
for _ in range(1400):
    x, y = rs.uniform(1080, 1960), rs.uniform(500, 900); z = coast_z(x, y)
    if z > 45 or any((x - a) ** 2 + (y - c) ** 2 < 24 ** 2 for a, c in town) or abs(y - (470 + max(0, x - 1150) * .13)) < 26: continue
    near = min(math.hypot(x - a, y - c) for a, c in ((1185, 560), (1210, 650), (1290, 720), (1420, 760), (1580, 770), (1720, 730), (1800, 640)))
    if near < 16: continue
    town.append((x, y)); k = 4 if rs.random() < .12 and z < 14 else rs.choice((1, 1, 2, 2, 3)); P("House_%d" % k, x, y, z - .8, rs.choice((0, 90, 180, 270)) + rs.uniform(-12, 12))
    if len(town) >= 170: break
SCATTER = dict(PalmTree=[], BroadleafTree=[], Bush=[])
for _ in range(135000):
    x, y = rs.uniform(-4100, 4100), rs.uniform(330, 5100)
    if rs.random() > .25 + .75 * smooth(3000, 900, math.hypot(x, (y - 700))) if False else (y > 2600 and rs.random() < .6): continue
    z = coast_z(x, y)
    if z < 3.2 or (abs(x) < 1000 and y < 590) or (y < 500 + max(0, x - 1150) * .2 and 900 < x < 3300 and y > 440): continue
    if 1060 < x < 1980 and y < 900 and any((x - a) ** 2 + (y - c) ** 2 < 15 ** 2 for a, c in town): continue
    if 1060 < x < 1980 and y < 900 and rs.random() < .7: continue
    g = fbm(x, y, 330, 3, 60)
    if z < 8: kind = "PalmTree" if rs.random() < .55 else "Bush"
    else:
        if g < -.2 and rs.random() < .8: continue
        if abs(coast_z(x + 6, y) - z) + abs(coast_z(x, y + 6) - z) > 9: continue
        kind = "BroadleafTree" if rs.random() < .72 else "Bush"
    SCATTER[kind].append([round(x, 1), round(y, 1), round(z - .3, 2), round(rs.uniform(0, 360)), round(rs.uniform(.85, 1.65), 2)])
print("scatter", {k: len(v) for k, v in SCATTER.items()}, flush=True)
P("Fill_Partial", 0, 0, 0, phases=[2]); P("Fill_Full", 0, 0, 0, phases=[3, 4, 5, 6])

# channel + breakwater
bw = [(760, 330), (775, 40), (740, -190), (600, -370), (380, -455)]
seg = []
for (x0, y0), (x1, y1) in zip(bw, bw[1:]):
    L = math.hypot(x1 - x0, y1 - y0); n = math.ceil(L / 54); a = math.degrees(math.atan2(y1 - y0, x1 - x0))
    seg += [(x0 + (x1 - x0) * (i + .5) / n, y0 + (y1 - y0) * (i + .5) / n, a) for i in range(n)]
for i, (x, y, a) in enumerate(seg):
    f = i / len(seg)
    rough = [p for p, lim in ((2, .4), (3, .8)) if f < lim]
    capped = [4, 5, 6] if f < .6 else [5, 6]
    if 4 not in capped: rough = rough + [4]
    if rough: P("Breakwater_Rough", x, y, -.06 * (i % 2), a, rough, "channel")
    P("Breakwater_Capped", x, y, -.06 * (i % 2), a, capped, "channel")
P("Beacon", *bw[-1], 6, phases=[5, 6], area="channel")
P("Dredger", -100, -170, 0, 0, [1], "channel", path([(-380, -150), (330, -150), (420, -190), (330, -230), (-380, -230), (-470, -190)], 150))
P("Dredger", 200, -300, 0, 0, [2], "channel", path([(-150, -270), (300, -270), (360, -300), (300, -335), (-150, -335), (-220, -300)], 130))
P("SurveyBoat", 0, 60, 0, 0, [1], "quay", path([(-450, 40), (450, 40), (470, 65), (450, 90), (-450, 90), (-470, 65)], 110))
P("SurveyBoat", 300, 0, 0, 0, [1], "channel", path([(560, 180), (640, 0), (600, -200), (520, -200), (480, 0), (500, 180)], 90))
P("RockBarge", *seg[len(seg) * 4 // 10][:2], 0, 60, [2], "channel"); P("RockBarge", seg[len(seg) * 8 // 10][0] - 30, seg[len(seg) * 8 // 10][1] + 50, 0, 25, [3], "channel")
P("Tug", 500, 60, 0, 0, [2, 3], "channel", path([(560, 90), (660, 40), (640, -110), (520, -90)], 80))
for i, x in enumerate((-700, -400, -100, 200)): P("Buoy", x, -210 if i % 2 else -330, 0, phases=[1, 2, 3, 4, 5, 6], area="channel")

# survey markers and site camp
for i in range(26): P("SurveyMarker", -560 + i * 45, 372 + 10 * (i % 3), 3.8, phases=[1], area="yard", scale=2.2)
for i, (x, y, w) in enumerate(((160, 420, 0), (176, 420, 0), (192, 420, 0), (160, 436, 180), (176, 436, 180), (214, 428, 90))): P("SiteOffices", x, y, 4, w, [1, 2, 3, 4] if i < 3 else [2, 3, 4], "warehouses")
for i in range(5): P("DumpTruck", 236 + i * 6, 432, 4, 90, [1, 2, 3], "warehouses")
for i in range(3): P("Excavator_Base", 140 - i * 11, 442, 4, 90, [2, 3], "warehouses"); P("Excavator_Upper", 140 - i * 11, 442, 5.1, 90, [2, 3], "warehouses")
rq = random.Random(11)
for ph, x0, x1, y0, y1, n in ((1, -420, 340, 378, 440, 12), (2, -520, 330, 380, 440, 16), (3, -560, 560, 70, 430, 44), (4, -120, 560, 60, 340, 26), (4, -560, 0, 360, 372, 5), (5, -560, 560, 75, 100, 14), (5, -560, 0, 352, 368, 7), (3, 330, 470, 230, 270, 6), (3, -110, 130, 215, 280, 8)):
    for i in range(n): P(rq.choice(("YardClutter", "MaterialStacks", "PileStack", "YardClutter", "LightTower", "LightTower")), rq.uniform(x0, x1), rq.uniform(y0, y1), 4.02, rq.uniform(0, 360), [ph], "yard")
P("SupportShip", 470, -330, 0, 155, [3, 4, 5, 6], "channel"); P("SupportShip", -760, -420, 0, 20, [5, 6], "channel")
for x in (-380, 60): P("Excavator_Base", x, 385, 4, 20, [1], "yard"); P("Excavator_Upper", x, 385, 5.1, 20, [1], "yard", swing(70, 14))
P("Bulldozer", -200, 400, 4, 0, [1], "warehouses", path([(-240, 395), (-120, 395), (-110, 405), (-120, 415), (-240, 415), (-250, 405)], 40))

# reclamation
for i, (x, y) in enumerate(((-480, 200), (-420, 250), (-300, 230), (-230, 300), (-60, 310), (90, 330))):
    P("SandPile", x, y, 2.6, i * 40, [2], "yard")
for i in range(5): P("DumpTruck", -300, 330, 4, 0, [2], "yard", dict(path([(330, 415), (-420, 405), (-500, 330), (-500, 170), (-440, 150), (-390, 200), (-370, 330), (-300, 372), (330, 385)], 100), offset=i / 5, z=[4, 4, 4, 4, 4, 4, 4, 4, 4]))
for x, y in ((-540, 130), (-360, 160), (-240, 260)): P("Bulldozer", x, y, 3.8, 0, [2], "yard", path([(x - 30, y), (x + 30, y), (x + 35, y + 6), (x + 30, y + 12), (x - 30, y + 12), (x - 35, y + 6)], 35))
for x, y, a in ((-450, 285, 40), (-120, 345, 200)): P("Excavator_Base", x, y, 4, a, [2], "yard"); P("Excavator_Upper", x, y, 5.1, a, [2], "yard", swing(80, 12))

# quay: 24 bays, x -600..600
for i in range(24):
    x = -575 + i * 50
    st = {3: "Quay_Deck" if i < 6 else "Quay_Beams" if i < 11 else "Quay_Piles" if i < 17 else None, 4: "Quay_Finished" if i < 12 else "Quay_Deck" if i < 20 else "Quay_Beams", 5: "Quay_Finished", 6: "Quay_Finished"}
    for a in ("Quay_Piles", "Quay_Beams", "Quay_Deck", "Quay_Finished"):
        ph = [p for p, s in st.items() if s == a]
        if ph: P(a, x, 0, 0, 0, ph, "quay")
        if ph and a == "Quay_Finished": [P("Bollard", x + q, 1.5, 4, 0, ph, "quay") for q in (-18.7, -6.2, 6.2, 18.7)]
for x, ph in ((270, [3]), (150, [3]), (560, [4])):
    r = P("PilingRig", x, 52, Z, -90, ph, "quay"); P("PilingRig_Hammer", 6.6, 0, 24, 0, ph, "quay", slide("z", 5, 1.8), r)
for x, a, ph in ((-60, -90, [3]), (60, -70, [3]), (420, -90, [4]), (-130, -60, [5])): P("CrawlerCrane_Base", x, 60, Z, a, ph, "quay"); P("CrawlerCrane_Upper", x, 60, Z + 1.6, a, ph, "quay", swing(50, 26))
for x in (200, 330, 420): P("PileStack", x, 80, Z, 0, [3], "quay")
for i in range(3): P("ConcreteMixer", -300, 70, Z, 0, [3, 4], "quay", dict(path([(-520, 58), (-60, 72), (-40, 84), (-60, 96), (-520, 96), (-540, 78)], 75), offset=i / 3))

# yard tiles y 45..345
for i in range(24):
    for j in range(6):
        x, y = -575 + i * 50, 67 + j * 50
        road = j in (0, 3)
        P("Tile_Road" if road else "Tile_Asphalt", x, y, Z, 0, [5, 6], "yard")
        P("Tile_Asphalt" if i < 9 else "Tile_Utilities" if i < 16 else "Tile_Gravel", x, y, Z, 0, [4], "yard")
P("RoadRoller", -130, 120, Z, 0, [4], "yard", path([(-190, 120), (-130, 120), (-126, 124), (-130, 128), (-190, 128), (-194, 124)], 30))
P("RoadRoller", -150, 260, Z, 0, [4], "yard", path([(-210, 260), (-140, 260), (-136, 264), (-140, 268), (-210, 268), (-214, 264)], 34))
for x, y in ((120, 160), (240, 260), (330, 120)): P("Excavator_Base", x, y, Z, 30, [4], "yard"); P("Excavator_Upper", x, y, Z + 1.1, 30, [4], "yard", swing(75, 13))
for i in range(4): P("DumpTruck", 0, 220, Z, 0, [4], "yard", dict(path([(560, 217), (30, 217), (15, 205), (30, 193), (540, 193), (575, 205)], 85), offset=i / 4))
cols = (-440, -220, 0, 220, 440); rows = (120, 164, 256, 300)
for i, x in enumerate(cols):
    for j, y in enumerate(rows):
        k = "ABC"[(i * 2 + j) % 3]
        P("ContainerBlock_" + k, x, y, Z + .1, 0, [6], "yard")
        if (i + j) % 2 == 0:
            ph = [5, 6] if i in (0, 1) else [6]
            r = P("RTG_Frame", x, y, Z + .18, 0, ph, "yard", slide("x", 48, 46, (i + j) / 7)); P("RTG_Trolley", 0, 0, 19, 0, ph, "yard", slide("y", 8, 17, i / 5), r)
for x in range(-550, 600, 220):
    P("LightMast", x, 93, Z, 0, [4, 5, 6] if x < 0 else [5, 6], "yard"); P("LightMast", x, 328, Z, 0, [5, 6], "yard")

# ship-to-shore cranes (local waterside rail = quay y 5)
for i, x in enumerate((-460, -330, -200, 90, 220, 350)):
    ship = [6]
    if i < 2: full = [5, 6]
    else:
        full = [6]; P("STS_Stage2" if i < 4 else "STS_Stage1", x, 5, Z + .16, 0, [5], "quay")
    r = P("STS_Frame", x, 5, Z + .16, 0, full, "quay", slide("x", 14, 70, i / 6)); P("STS_Trolley", 0, -10, 39.4, 0, full, "quay", slide("y", 26, 24, i / 5), r)
P("ContainerShip", -330, -22, 0, 180, [6], "quay"); P("ContainerShip", 225, -22, 0, 180, [6], "quay")
P("ContainerShip", -900, -290, 0, 0, [6], "channel", path([(-2200, -330), (-1400, -310), (-700, -290), (0, -290), (250, -300)], 160, False))
P("Tug", 100, -250, 0, 0, [5, 6], "channel", path([(-300, -140), (200, -130), (320, -190), (200, -240), (-300, -220), (-400, -180)], 100))
for i in range(8): P("ContainerTruck_" + ("Red", "Blue", "White")[i % 3], 0, 60, Z + .18, 0, [6], "quay", dict(path([(-560, 62), (560, 62), (585, 75), (585, 200), (560, 211), (-560, 211), (-585, 200), (-585, 75)], 140), offset=i / 8))
for i in range(5): P("ContainerTruck_" + ("White", "Red", "Blue")[i % 3], 0, 200, Z + .18, 0, [6], "gate", dict(path([(585, 224), (100, 224), (88, 300), (100, 352), (430, 352), (430, 470), (446, 470), (446, 352), (585, 338)], 150), offset=i / 5))

# warehouses + operations
for i, x in enumerate((-520, -415, -310, -205)):
    P("Warehouse_Stage1", x, 402, Z, 0, [4] if i < 3 else [], "warehouses") if i < 3 else None
    if i >= 2: P("Warehouse_Stage1" if i == 3 else "Warehouse_Stage2", x, 402, Z, 0, [5], "warehouses")
    P("Warehouse_Stage3", x, 402, Z, 0, [5, 6] if i < 2 else [6], "warehouses")
P("Operations_Stage1", -60, 402, Z, 0, [4], "warehouses"); P("Operations_Stage2", -60, 402, Z, 0, [5], "warehouses"); P("Operations_Stage3", -60, 402, Z, 0, [6], "warehouses")
for x, y, ph in ((-20, 402, [4, 5]), (-362, 440, [4])): P("TowerCrane_Mast", x, y, Z, 0, ph, "warehouses"); P("TowerCrane_Jib", x, y, Z + 45, 90, ph, "warehouses", swing(110, 40))

# access road through the gate, hardstanding round the buildings
for ph, tile in (([4], "Tile_Gravel"), ([5, 6], "Tile_Asphalt")):
    for x in range(-565, 0, 50):
        for y in (366.5, 416.5): P(tile, x, y, Z - .06, 0, ph, "warehouses")
    for y in (366.5, 416.5, 466.5):
        for x in (413, 463): P(tile, x, y, Z - .06, 0, ph, "gate")
for i in range(9): P("Tile_Road", 513 + i * 50, 470, Z - .05, 0, [5, 6], "gate")
# extra plant so the early phases look busy
for i in range(4): P("DumpTruck", 0, 420, 4, 0, [1], "warehouses", dict(path([(-300, 425), (260, 425), (275, 437), (260, 450), (-300, 450), (-315, 437)], 95), offset=i / 4))
for x, y, a in ((-300, 392, -60), (-90, 388, -80), (300, 395, -100)): P("Excavator_Base", x, y, 4, a, [1], "yard"); P("Excavator_Upper", x, y, 5.1, a, [1], "yard", swing(65, 11))
for i in range(5): P("DumpTruck", 0, 0, 4, 0, [2], "yard", dict(path([(-60, 395), (-250, 390), (-330, 240), (-420, 130), (-530, 110), (-560, 200), (-470, 300), (-200, 372)], 90), offset=i / 5))
for x, y, a in ((-500, 95, -90), (-300, 200, -40), (60, 350, -80), (260, 365, -90)): P("Excavator_Base", x, y, 4, a, [2], "yard"); P("Excavator_Upper", x, y, 5.1, a, [2], "yard", swing(75, 13))
for x, y in ((-460, 90), (-150, 300), (20, 340)): P("Bulldozer", x, y, 4, 0, [2], "yard", path([(x - 25, y), (x + 25, y), (x + 30, y + 6), (x + 25, y + 12), (x - 25, y + 12), (x - 30, y + 6)], 32))
for i in range(5): P("DumpTruck", 0, 0, 4, 0, [3], "yard", dict(path([(560, 330), (-540, 330), (-560, 310), (-540, 150), (540, 150), (575, 170)], 130), offset=i / 5))
for x, y in ((-350, 230), (0, 240), (330, 230)): P("RoadRoller", x, y, 4, 0, [3], "yard", path([(x - 40, y), (x + 40, y), (x + 44, y + 4), (x + 40, y + 8), (x - 40, y + 8), (x - 44, y + 4)], 36)); P("Bulldozer", x + 60, y + 40, 4, 0, [3], "yard", path([(x + 30, y + 40), (x + 90, y + 40), (x + 95, y + 46), (x + 90, y + 52), (x + 30, y + 52), (x + 25, y + 46)], 34))
for i in range(4): P("ConcreteMixer", 0, 0, Z + .18, 0, [5], "warehouses", dict(path([(-540, 361), (0, 361), (15, 352), (0, 344), (-540, 344), (-555, 352)], 90), offset=i / 4))
for x in (-270, 100, 300): P("CrawlerCrane_Base", x, 58, Z + .18, -90, [5], "quay"); P("CrawlerCrane_Upper", x, 58, Z + 1.78, -90, [5], "quay", swing(40, 28))

for i in range(24): P("Fence", -575 + i * 50, 352, Z, 0, [5, 6], "yard") if not 380 < -575 + i * 50 < 500 and i % 6 != 3 else None
for i in range(23): P("Fence", -565 + i * 50, 497, Z, 0, [4, 5, 6], "warehouses")
for i, (x, y, ph) in enumerate(((-480, 370, [4, 5]), (-300, 366, [4, 5]), (-140, 425, [4, 5]), (20, 425, [4, 5]), (300, 75, [4]), (-420, 78, [3]), (-250, 80, [3]), (60, 85, [3]), (480, 85, [3, 4]), (200, 300, [4]), (420, 240, [4]), (90, 100, [4]))): P("MaterialStacks", x, y, Z + .15, i * 35, ph, "warehouses" if y > 350 else "quay")
for i in range(14): P("Barriers", -540 + i * 82, 48, Z + .02, 0, [3, 4, 5], "quay")
for i in range(6): P("Barriers", -500 + i * 80, 356, Z, 0, [4, 5], "warehouses")
# gate + rail (tracks along x at y 395/402, x 80..600+)
P("Gate_Frame", 438, 430, Z, 0, [4], "gate"); P("Gate_Finished", 438, 430, Z, 0, [5, 6], "gate")
for i in range(18):
    x = 125 + i * 50
    for k, y in enumerate((384, 392)):
        P("RailTrack", x, y, Z, 0, ([4, 5, 6] if k == 0 and i > 8 else [5, 6]), "gate")
for k in range(9):
    a = "Locomotive" if k == 0 else "RailWagon_%d" % (k % 3 + 1); d = 0 if k == 0 else 23 + (k - 1) * 26.6
    P(a, 900 - d, 384, Z + .6, 0, [6], "gate", dict(type="line", a=[330 - d, 384], b=[900 - d, 384], period=80))
    if k: P("RailWagon_%d" % (k % 3 + 1), 130 + k * 26.6, 392, Z + .6, 0, [6], "gate")

AREAS = dict(  # target x,y,z ; distance ; compass yaw the camera looks along (deg, 90 = +Y) ; pitch
    overview=dict(label="Full port", target=[80, 130, 0], dist=960, yaw=108, pitch=-21),
    quay=dict(label="Quay", target=[120, 14, 20], dist=215, yaw=132, pitch=-15),
    yard=dict(label="Container yard", target=[-250, 190, 6], dist=210, yaw=58, pitch=-24),
    warehouses=dict(label="Warehouses", target=[-160, 400, 12], dist=230, yaw=62, pitch=-18),
    gate=dict(label="Gate and rail", target=[410, 412, 6], dist=170, yaw=118, pitch=-20),
    channel=dict(label="Breakwater and channel", target=[600, -160, 0], dist=520, yaw=66, pitch=-20))
VIEWS = {  # closer look per phase: (phase, area): target, distance, yaw, pitch
    (1, "quay"): ([-60, -150, 2], 210, 100, -12), (1, "yard"): ([-120, 390, 5], 95, 65, -15), (1, "warehouses"): ([150, 425, 5], 110, 112, -17), (1, "gate"): ([300, 396, 4], 75, 100, -15), (1, "channel"): ([590, -40, 0], 270, 70, -15),
    (2, "quay"): ([-460, 105, 4], 120, 70, -16), (2, "yard"): ([-300, 212, 5], 115, 78, -16), (2, "warehouses"): ([0, 380, 5], 150, 112, -17), (2, "gate"): ([270, 385, 5], 120, 118, -17), (2, "channel"): ([700, 30, 0], 320, 62, -17),
    (3, "quay"): ([90, 40, 10], 135, 128, -14), (3, "yard"): ([20, 250, 4], 150, 70, -18), (3, "warehouses"): ([0, 350, 4], 200, 105, -18), (3, "gate"): ([390, 250, 4], 150, 110, -18), (3, "channel"): ([660, -260, 0], 330, 60, -17),
    (4, "quay"): ([440, 30, 10], 160, 122, -14), (4, "yard"): ([-130, 190, 5], 170, 42, -20), (4, "warehouses"): ([-330, 405, 14], 180, 62, -15), (4, "gate"): ([438, 428, 6], 110, 118, -17),
    (5, "quay"): ([150, 20, 22], 165, 128, -12), (5, "yard"): ([-300, 170, 8], 180, 55, -18), (5, "warehouses"): ([-130, 405, 16], 185, 62, -14), (5, "gate"): ([438, 420, 6], 130, 118, -17)}
VIEWS = [VIEWS.get((p, a)) or (v["target"], v["dist"], v["yaw"], v["pitch"]) for p in range(1, 7) for a, v in AREAS.items()]
PHASES = ["Survey and dredging", "Land reclamation", "Quay wall and piling", "Yard and utilities", "Cranes and buildings", "Working port"]
json.dump(dict(units="m, Blender axes; Unreal = (x*100, -y*100, z*100), yaw -> -yaw", phases=PHASES, areas=AREAS, materials=MATS, items=ITEMS, scatter=SCATTER, views=VIEWS), open(os.path.join(OUT, "layout.json"), "w"), indent=1)

# ================================================================ export
sc = bpy.context.scene
sc.unit_settings.system = "METRIC"
stats = {}
for n, me in KIT.items():
    ob = bpy.data.objects.new("SM_" + n, me); sc.collection.objects.link(ob)
    bpy.ops.object.select_all(action="DESELECT"); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "models", "SM_%s.fbx" % n), use_selection=True, object_types={"MESH"}, apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", mesh_smooth_type="FACE", add_leaf_bones=False, bake_anim=False)
    sc.collection.objects.unlink(ob); bpy.data.objects.remove(ob); stats[n] = len(me.polygons)

# ================================================================ assembled scene and previews
def start(it):
    m = it["motion"]; loc = list(it["loc"]); yaw = it["yaw"]
    if m and m["type"] == "path":
        pts = m["pts"]; cl = pts + [pts[0]] if m["closed"] else pts
        ls = [math.dist(a[:2], c[:2]) for a, c in zip(cl, cl[1:])]; t = (m.get("offset", 0) + (.0 if m["closed"] else .8)) % 1 * sum(ls)
        for a, c, l in zip(cl, cl[1:], ls):
            if t <= l: loc[0], loc[1] = a[0] + (c[0] - a[0]) * t / l, a[1] + (c[1] - a[1]) * t / l; yaw = math.degrees(math.atan2(c[1] - a[1], c[0] - a[0])); break
            t -= l
    return loc, yaw


objs = {}
cols_ = {p: bpy.data.collections.new("Phase_%d" % p) for p in ALL}
for c in cols_.values(): sc.collection.children.link(c)
for it in ITEMS:
    loc, yaw = start(it); ob = bpy.data.objects.new(it["id"], KIT[it["asset"]]); ob.location = loc; ob.rotation_euler.z = math.radians(yaw); ob.scale = [it["scale"]] * 3
    if it["parent"]: ob.parent = objs[it["parent"]]
    objs[it["id"]] = ob
    for p in it["phases"]: cols_[p].objects.link(ob)
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sun.data.energy = 3.2; sun.data.angle = .02; sun.rotation_euler = (math.radians(52), 0, math.radians(35)); sc.collection.objects.link(sun)
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
bg = next((n for n in w.node_tree.nodes if n.type == "BACKGROUND"), None)
if bg is None:
    bg = w.node_tree.nodes.new("ShaderNodeBackground"); wo = w.node_tree.nodes.new("ShaderNodeOutputWorld"); w.node_tree.links.new(bg.outputs[0], wo.inputs[0])
bg.inputs[0].default_value = (.42, .60, .82, 1); bg.inputs[1].default_value = .75
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); cam.data.clip_end = 20000; cam.data.lens = 32; sc.collection.objects.link(cam); sc.camera = cam
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "port_kit.blend"))


def shot(phase, area, name, res=(960, 540), spp=12):
    a = AREAS[area]; y, p = math.radians(a["yaw"]), math.radians(a["pitch"]); d = Vector((math.cos(p) * math.cos(y), math.cos(p) * math.sin(y), math.sin(p)))
    cam.location = Vector(a["target"]) - d * a["dist"]; cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    vis = {o for o in cols_[phase].objects}
    for o in objs.values(): o.hide_render = o not in vis
    sc.render.resolution_x, sc.render.resolution_y = res; sc.cycles.samples = spp
    sc.render.filepath = os.path.join(OUT, "previews", name + ".png"); bpy.ops.render.render(write_still=True)


if RENDER:
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.use_denoising = True; sc.view_settings.view_transform = "AgX"; sc.view_settings.exposure = .3
    for p in (1, 6): shot(p, "overview", "overview_p%d" % p); print("RENDERED", p, flush=True)
    for a in AREAS:
        if a != "overview": shot(6, a, "%s_p6" % a)
print("KIT", len(KIT), "meshes", sum(stats.values()), "faces; ITEMS", len(ITEMS), {p: sum(p in i["phases"] for i in ITEMS) for p in ALL})
json.dump({n: [[round(min(v.co[i] for v in m.vertices), 3) for i in range(3)], [round(max(v.co[i] for v in m.vertices), 3) for i in range(3)]] for n, m in KIT.items()}, open(os.path.join(OUT, 'bounds.json'), 'w'))
print("BUILD_OK")
